#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
MQTT设备控制器
订阅设备数据topic，当收到数据时自动下发固定指令
"""

import paho.mqtt.client as mqtt
import json
import logging
import logging.handlers
import time
import re
import os
import glob
from datetime import datetime, timedelta
from typing import Dict, Set
from config import MQTT_CONFIG, DEVICE_CONFIG, LOG_CONFIG

# 配置日志
def setup_logging():
    """设置日志配置"""
    logger = logging.getLogger(__name__)
    logger.setLevel(getattr(logging, LOG_CONFIG["level"]))
    
    # 清除现有的处理器
    logger.handlers.clear()
    
    # 创建格式化器
    formatter = logging.Formatter(LOG_CONFIG["format"])
    
    # 文件处理器 - 使用轮转日志
    if LOG_CONFIG.get("enable_rotation", True):
        file_handler = logging.handlers.RotatingFileHandler(
            LOG_CONFIG["file"],
            maxBytes=LOG_CONFIG.get("max_size", 10 * 1024 * 1024),
            backupCount=LOG_CONFIG.get("backup_count", 5),
            encoding='utf-8'
        )
    else:
        file_handler = logging.FileHandler(LOG_CONFIG["file"], encoding='utf-8')
    
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)
    
    # 控制台处理器
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)
    
    return logger

logger = setup_logging()

class MQTTDeviceController:
    def __init__(self, broker_host=None, broker_port=None, username=None, password=None):
        """
        初始化MQTT设备控制器
        
        Args:
            broker_host: MQTT代理服务器地址（可选，默认使用配置文件）
            broker_port: MQTT代理服务器端口（可选，默认使用配置文件）
            username: MQTT用户名（可选，默认使用配置文件）
            password: MQTT密码（可选，默认使用配置文件）
        """
        self.broker_host = broker_host or MQTT_CONFIG["broker_host"]
        self.broker_port = broker_port or MQTT_CONFIG["broker_port"]
        self.username = username or MQTT_CONFIG["username"]
        self.password = password or MQTT_CONFIG["password"]
        
        # 创建MQTT客户端
        self.client = mqtt.Client()
        self.client.on_connect = self.on_connect
        self.client.on_message = self.on_message
        self.client.on_disconnect = self.on_disconnect
        self.connected = False
        self.reconnect_attempts = 0
        self.max_reconnect_attempts = 5
        
        # 设置认证信息
        if self.username and self.password:
            self.client.username_pw_set(self.username, self.password)
        
        # 数据topic模式: dt/V01/GPRSV2/{可选中间层级}/BATT/设备id
        # 使用配置文件中的设备ID模式
        device_pattern = DEVICE_CONFIG["device_id_pattern"]
        # 去掉设备ID模式的首尾^$符号，提取括号内的内容
        if device_pattern.startswith('^(') and device_pattern.endswith(')$'):
            device_pattern_clean = device_pattern[2:-2]  # 去掉 ^( 和 )$
        else:
            device_pattern_clean = device_pattern[1:-1] if device_pattern.startswith('^') and device_pattern.endswith('$') else device_pattern
        self.data_topic_pattern = re.compile(
            f'^dt/V01/GPRSV2/[^/]*/BATT/({device_pattern_clean})$'
        )
        self.data_topic_patterns = DEVICE_CONFIG.get(
            "data_topic_patterns",
            [DEVICE_CONFIG["data_topic_pattern"]]
        )
        # 指令topic模板: cmd/V01/GPRSV2//CG/设备id
        self.command_topic_template = DEVICE_CONFIG["command_topic_template"]
        
        # 指令配置
        self.command_message = DEVICE_CONFIG["command_message"]
        self.command_qos = DEVICE_CONFIG.get("command_qos", 1)
        
        # 版本检查配置
        self.version_check_config = DEVICE_CONFIG["version_check"]
        self.additional_checks_config = DEVICE_CONFIG["additional_checks"]
        
        # 设备管理配置
        self.device_management_config = DEVICE_CONFIG["device_management"]
        
        # 发送间隔配置
        self.send_timing_config = DEVICE_CONFIG["send_timing"]
        
        # 记录成功下发指令的设备ID
        self.sent_devices = set()
        
        # 设备ID记录文件
        self.devices_file = self.device_management_config["record_file"]
        
        # 加载已记录的设备ID
        self.load_sent_devices()
        
        # 清理旧日志文件
        self.cleanup_old_logs()
    
    def clean_json_data(self, data: str) -> str:
        """
        清理JSON数据，修复无效的数字格式
            
        Args:
            data: 原始JSON字符串
                
        Returns:
            清理后的JSON字符串
        """
        import re
            
        # 修复1：字符串值中的浮点数前导零（如 "03.075" -> "3.075"）
        pattern = r'":0+(\d+\.\d+)"'
        cleaned_data = re.sub(pattern, r':"\1"', data)
        
        # 修复2：数字字面量中的浮点数前导零（如 :014.256 -> :14.256, [00.5 -> [0.5）
        pattern2 = r'(?<=[:\[,])0+(\d+\.\d+)'
        cleaned_data = re.sub(pattern2, r'\1', cleaned_data)
        
        # 修复3：数字字面量中的整数前导零（如 :007 -> :7, [008 -> [8）
        pattern3 = r'(?<=[:\[,])\s*0+([1-9]\d*)(?=\s*[,}\]])'
        cleaned_data = re.sub(pattern3, r'\1', cleaned_data)
                
        return cleaned_data
    
    def attempt_reconnect(self):
        """尝试重连MQTT"""
        if self.reconnect_attempts < self.max_reconnect_attempts:
            self.reconnect_attempts += 1
            logger.info(f"原始指令控制器尝试重连 ({self.reconnect_attempts}/{self.max_reconnect_attempts})")
            try:
                self.client.reconnect()
            except Exception as e:
                logger.error(f"原始指令控制器重连失败: {e}")
        else:
            logger.error("原始指令控制器重连次数超限，停止重连")
    
    def on_connect(self, client, userdata, flags, rc):
        """MQTT连接回调"""
        if rc == 0:
            self.connected = True
            self.reconnect_attempts = 0
            logger.info("原始指令控制器成功连接到MQTT代理服务器")
            # 订阅所有设备数据topic
            self.subscribe_to_device_topics()
        else:
            self.connected = False
            logger.error(f"原始指令控制器连接MQTT代理服务器失败，错误代码: {rc}")
    
    def on_disconnect(self, client, userdata, rc):
        """MQTT断开连接回调"""
        self.connected = False
        if rc != 0:
            logger.warning("原始指令控制器与MQTT代理服务器意外断开连接")
            # 尝试重连
            self.attempt_reconnect()
        else:
            logger.info("原始指令控制器与MQTT代理服务器正常断开连接")
    
    def on_message(self, client, userdata, msg):
        """MQTT消息接收回调"""
        try:
            topic = msg.topic
            payload = msg.payload.decode('utf-8')
            
            # 检查是否是设备数据topic
            match = self.data_topic_pattern.match(topic)
            if match:
                device_id = match.group(1)
                logger.info(f"收到消息 - Topic: {topic}, Payload: {payload}")
                logger.info(f"检测到设备 {device_id} 的数据")
                
                # 处理设备数据并发送指令
                self.handle_device_data(device_id, payload)
            # 不符合目标订阅范围的topic直接忽略，不记录日志
                
        except Exception as e:
            logger.error(f"处理消息时发生错误: {e}")
    
    def subscribe_to_device_topics(self):
        """订阅所有设备数据topic"""
        # 使用通配符订阅所有匹配的topic
        for topic_pattern in self.data_topic_patterns:
            result = self.client.subscribe(topic_pattern, qos=MQTT_CONFIG["qos"])
            
            if result[0] == mqtt.MQTT_ERR_SUCCESS:
                logger.info(f"成功订阅设备数据topic: {topic_pattern}")
            else:
                logger.error(f"订阅设备数据topic失败: {topic_pattern}")
    
    def handle_device_data(self, device_id: str, data: str):
        """
        处理设备数据并发送指令
        
        Args:
            device_id: 设备ID
            data: 设备数据
        """
        try:
            # 记录设备数据
            logger.info(f"设备 {device_id} 数据: {data}")
            
            # 解析JSON数据
            try:
                # 预处理JSON数据，修复无效的数字格式
                cleaned_data = self.clean_json_data(data)
                json_data = json.loads(cleaned_data)
                
                # 检查设备是否符合所有条件
                if self.check_device_conditions(device_id, json_data):
                    # 检查是否已经向该设备发送过指令
                    if not self.device_management_config["prevent_duplicate"] or device_id not in self.sent_devices:
                        # 发送指令到对应设备
                        self.send_command_to_device(device_id)
                    else:
                        logger.info(f"设备 {device_id} 已经发送过指令，跳过")
                else:
                    logger.info(f"设备 {device_id} 不符合条件，跳过指令下发")
                    
            except json.JSONDecodeError as e:
                logger.error(f"解析设备 {device_id} 的JSON数据失败: {e}")
                logger.error(f"原始数据: {data}")
            except Exception as e:
                logger.error(f"处理设备 {device_id} 数据时发生错误: {e}")
            
        except Exception as e:
            logger.error(f"处理设备 {device_id} 数据时发生错误: {e}")
    
    def check_device_conditions(self, device_id: str, json_data: dict) -> bool:
        """
        检查设备是否符合所有条件
        
        Args:
            device_id: 设备ID
            json_data: 设备JSON数据
            
        Returns:
            bool: 是否符合条件
        """
        try:
            # 检查版本条件
            if self.version_check_config["enabled"]:
                if not self.check_version_condition(device_id, json_data):
                    return False
            
            # 检查额外条件
            if self.additional_checks_config["enabled"]:
                if not self.check_additional_conditions(device_id, json_data):
                    return False
            
            return True
            
        except Exception as e:
            logger.error(f"检查设备 {device_id} 条件时发生错误: {e}")
            return False
    
    def check_version_condition(self, device_id: str, json_data: dict) -> bool:
        """检查版本条件"""
        try:
            field_path = self.version_check_config["field_path"]
            target_version = self.version_check_config["target_version"]
            operator = self.version_check_config["operator"]
            
            # 获取版本值
            version_value = self.get_json_field_value(json_data, field_path)
            logger.info(f"设备 {device_id} 版本信息: {version_value}")
            
            # 比较版本
            if operator == "equals":
                result = version_value == target_version
            elif operator == "greater_than":
                result = self.compare_versions(version_value, target_version) > 0
            elif operator == "less_than":
                result = self.compare_versions(version_value, target_version) < 0
            elif operator == "contains":
                result = target_version in str(version_value)
            else:
                logger.warning(f"未知的比较操作符: {operator}")
                result = False
            
            if result:
                logger.info(f"设备 {device_id} 版本符合条件 ({field_path}={version_value})")
            else:
                logger.info(f"设备 {device_id} 版本不符合条件 ({field_path}={version_value}, 目标={target_version}, 操作符={operator})")
            
            return result
            
        except Exception as e:
            logger.error(f"检查设备 {device_id} 版本条件时发生错误: {e}")
            return False
    
    def check_additional_conditions(self, device_id: str, json_data: dict) -> bool:
        """检查额外条件"""
        try:
            checks = self.additional_checks_config["checks"]
            
            for check in checks:
                field_path = check["field_path"]
                operator = check["operator"]
                value = check["value"]
                description = check.get("description", f"{field_path} {operator} {value}")
                
                field_value = self.get_json_field_value(json_data, field_path)
                
                # 执行比较
                if operator == "equals":
                    result = field_value == value
                elif operator == "greater_than":
                    result = float(field_value) > float(value)
                elif operator == "less_than":
                    result = float(field_value) < float(value)
                elif operator == "contains":
                    result = str(value) in str(field_value)
                else:
                    logger.warning(f"未知的比较操作符: {operator}")
                    result = False
                
                if not result:
                    logger.info(f"设备 {device_id} 不满足条件: {description}")
                    return False
                else:
                    logger.info(f"设备 {device_id} 满足条件: {description}")
            
            return True
            
        except Exception as e:
            logger.error(f"检查设备 {device_id} 额外条件时发生错误: {e}")
            return False
    
    def get_json_field_value(self, json_data: dict, field_path: str):
        """获取JSON字段值"""
        try:
            keys = field_path.split('.')
            value = json_data
            
            for key in keys:
                if isinstance(value, dict) and key in value:
                    value = value[key]
                else:
                    return None
            
            return value
        except Exception as e:
            logger.error(f"获取JSON字段值失败 {field_path}: {e}")
            return None
    
    def compare_versions(self, version1: str, version2: str) -> int:
        """比较版本号"""
        try:
            v1_parts = [int(x) for x in version1.split('.')]
            v2_parts = [int(x) for x in version2.split('.')]
            
            # 补齐长度
            max_len = max(len(v1_parts), len(v2_parts))
            v1_parts.extend([0] * (max_len - len(v1_parts)))
            v2_parts.extend([0] * (max_len - len(v2_parts)))
            
            for v1, v2 in zip(v1_parts, v2_parts):
                if v1 > v2:
                    return 1
                elif v1 < v2:
                    return -1
            
            return 0
        except Exception as e:
            logger.error(f"比较版本号失败 {version1} vs {version2}: {e}")
            return 0
    
    def send_command_to_device(self, device_id: str):
        """
        向指定设备发送固定指令
        
        Args:
            device_id: 设备ID
        """
        try:
            # 检查是否需要延迟发送
            if self.send_timing_config["enable_delay"]:
                delay = self.send_timing_config["original_delay"]
                if self.send_timing_config["random_delay_range"] > 0:
                    import random
                    random_delay = random.uniform(0, self.send_timing_config["random_delay_range"])
                    delay += random_delay
                
                if delay > 0:
                    logger.info(f"原始指令控制器延迟 {delay:.2f} 秒后发送指令到设备 {device_id}")
                    time.sleep(delay)
            
            # 构建指令topic
            command_topic = self.command_topic_template.format(device_id)
            
            # 发布指令
            result = self.client.publish(command_topic, self.command_message, qos=self.command_qos)
            
            if result.rc == mqtt.MQTT_ERR_SUCCESS:
                logger.info(f"成功向设备 {device_id} 发送指令: {self.command_message}")
                logger.info(f"指令topic: {command_topic}")
                
                # 记录成功发送指令的设备ID
                self.sent_devices.add(device_id)
                logger.info(f"已记录设备 {device_id} 到成功发送列表")
                
                # 保存到文件
                self.save_sent_devices()
                
                # 输出当前已发送指令的设备列表
                logger.info(f"当前已发送指令的设备列表: {list(self.sent_devices)}")
            else:
                logger.error(f"向设备 {device_id} 发送指令失败，错误代码: {result.rc}")
                
        except Exception as e:
            logger.error(f"向设备 {device_id} 发送指令时发生错误: {e}")
    
    def connect(self):
        """连接到MQTT代理服务器"""
        try:
            logger.info(f"原始指令控制器正在连接到MQTT代理服务器 {self.broker_host}:{self.broker_port}")
            self.client.connect(self.broker_host, self.broker_port, MQTT_CONFIG["keepalive"])
        except Exception as e:
            logger.error(f"原始指令控制器连接MQTT代理服务器时发生错误: {e}")
            raise
    
    def start(self):
        """启动MQTT客户端"""
        try:
            self.connect()
            logger.info("原始指令控制器已启动")
            logger.info("等待设备数据...")
            
            # 启动网络循环（非阻塞）
            self.client.loop_start()
            
            # 保持程序运行
            try:
                while True:
                    time.sleep(1)
            except KeyboardInterrupt:
                logger.info("收到中断信号，正在停止...")
                self.stop()
            
        except Exception as e:
            logger.error(f"运行时发生错误: {e}")
            self.stop()
    
    def get_sent_devices(self):
        """获取已发送指令的设备列表"""
        return list(self.sent_devices)
    
    def get_sent_devices_count(self):
        """获取已发送指令的设备数量"""
        return len(self.sent_devices)
    
    def load_sent_devices(self):
        """从文件加载已发送指令的设备ID"""
        try:
            if os.path.exists(self.devices_file):
                with open(self.devices_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    self.sent_devices = set(data.get('sent_devices', []))
                    logger.info(f"从文件加载了 {len(self.sent_devices)} 个已发送指令的设备ID")
                    logger.info(f"已发送指令的设备列表: {list(self.sent_devices)}")
            else:
                logger.info("设备ID记录文件不存在，从空列表开始")
        except Exception as e:
            logger.error(f"加载设备ID记录文件失败: {e}")
            self.sent_devices = set()
    
    def save_sent_devices(self):
        """保存已发送指令的设备ID到文件"""
        try:
            # 按ID末尾编号排序
            sorted_devices = self.get_sorted_devices()
            
            data = {
                'sent_devices': sorted_devices,
                'last_updated': time.strftime('%Y-%m-%d %H:%M:%S'),
                'total_count': len(self.sent_devices),
                'sorted_by': 'batch_and_suffix',
                'description': '按批次和设备ID末尾编号排序的设备列表'
            }
            with open(self.devices_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            logger.info(f"已保存 {len(self.sent_devices)} 个设备ID到文件: {self.devices_file}")
        except Exception as e:
            logger.error(f"保存设备ID记录文件失败: {e}")
    
    def get_sorted_devices(self):
        """获取按批次和编号排序的设备列表"""
        def get_sort_key(device_id):
            """获取排序键：(批次索引, 编号)"""
            try:
                # 使用配置中的前缀列表
                prefixes = DEVICE_CONFIG["device_id_prefixes"]
                for batch_index, prefix in enumerate(prefixes):
                    if device_id.startswith(prefix):
                        suffix = device_id[len(prefix):]  # 去掉前缀
                        suffix_num = int(suffix) if suffix.isdigit() else 0
                        return (batch_index, suffix_num)
                # 未知批次排在最后，按设备ID字符串排序
                return (999, device_id)
            except:
                return (999, device_id)
        
        # 按批次和编号排序
        sorted_devices = sorted(list(self.sent_devices), key=get_sort_key)
        return sorted_devices
    
    def clear_sent_devices(self):
        """清除所有已发送指令的设备ID记录"""
        try:
            old_count = len(self.sent_devices)
            self.sent_devices.clear()
            
            # 保存空记录
            self.save_sent_devices()
            
            logger.info(f"已清除 {old_count} 个设备ID记录")
            return old_count
        except Exception as e:
            logger.error(f"清除设备ID记录失败: {e}")
            return 0
    
    def get_device_statistics(self):
        """获取设备统计信息"""
        try:
            sorted_devices = self.get_sorted_devices()
            
            # 统计信息
            stats = {
                'total_count': len(self.sent_devices),
                'sorted_devices': sorted_devices,
                'first_device': sorted_devices[0] if sorted_devices else None,
                'last_device': sorted_devices[-1] if sorted_devices else None,
                'device_range': self._get_device_range(sorted_devices),
                'last_updated': self._get_last_updated_time()
            }
            
            return stats
        except Exception as e:
            logger.error(f"获取设备统计信息失败: {e}")
            return None
    
    def _get_device_range(self, sorted_devices):
        """获取设备ID范围信息"""
        if not sorted_devices:
            return "无设备记录"
        
        try:
            # 按前缀分组提取范围
            prefixes = DEVICE_CONFIG["device_id_prefixes"]
            range_parts = []
            for prefix in prefixes:
                suffixes = []
                for device_id in sorted_devices:
                    if device_id.startswith(prefix):
                        suffix = device_id[len(prefix):]
                        if suffix.isdigit():
                            suffixes.append(int(suffix))
                if suffixes:
                    range_parts.append(f"{prefix}{min(suffixes):04d} - {prefix}{max(suffixes):04d}")
            
            if range_parts:
                return "; ".join(range_parts)
            else:
                return "无法解析设备范围"
        except:
            return "解析设备范围失败"
    
    def _get_last_updated_time(self):
        """获取最后更新时间"""
        try:
            if os.path.exists(self.devices_file):
                with open(self.devices_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    return data.get('last_updated', '未知')
            return '从未更新'
        except:
            return '获取失败'
    
    def cleanup_old_logs(self):
        """清理旧的日志文件"""
        try:
            cleanup_days = LOG_CONFIG.get("cleanup_days", 30)
            cutoff_date = datetime.now() - timedelta(days=cleanup_days)
            
            # 查找所有日志文件
            log_pattern = f"{LOG_CONFIG['file']}.*"
            log_files = glob.glob(log_pattern)
            
            cleaned_count = 0
            for log_file in log_files:
                try:
                    # 获取文件修改时间
                    file_time = datetime.fromtimestamp(os.path.getmtime(log_file))
                    
                    # 如果文件超过指定天数，删除它
                    if file_time < cutoff_date:
                        os.remove(log_file)
                        cleaned_count += 1
                        logger.info(f"已删除旧日志文件: {log_file}")
                        
                except Exception as e:
                    logger.warning(f"删除日志文件 {log_file} 失败: {e}")
            
            if cleaned_count > 0:
                logger.info(f"日志清理完成，共删除 {cleaned_count} 个旧日志文件")
            else:
                logger.debug("没有需要清理的旧日志文件")
                
        except Exception as e:
            logger.error(f"清理旧日志文件时发生错误: {e}")
    
    def stop(self):
        """停止MQTT客户端"""
        logger.info("正在停止MQTT设备控制器...")
        logger.info(f"本次运行共向 {self.get_sent_devices_count()} 个设备发送了指令")
        logger.info(f"已发送指令的设备列表: {self.get_sent_devices()}")
        
        # 保存设备ID记录
        self.save_sent_devices()
        
        # 停止网络循环并断开连接
        if self.client:
            self.client.loop_stop()
            self.client.disconnect()
        logger.info("原始指令控制器已停止")

def main():
    """主函数"""
    # 创建并启动控制器（使用配置文件中的设置）
    controller = MQTTDeviceController()
    
    try:
        controller.start()
    except Exception as e:
        logger.error(f"启动失败: {e}")

if __name__ == "__main__":
    main()

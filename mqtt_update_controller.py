#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
MQTT设备更新控制器
用于发送更新指令到设备并记录发送状态
"""

import json
import time
import logging
import logging.handlers
import threading
from datetime import datetime
from paho.mqtt import client as mqtt_client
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

# 设置日志
logger = setup_logging()

class MQTTUpdateController:
    def __init__(self, broker_host=None, broker_port=None, username=None, password=None):
        """
        初始化MQTT更新控制器
        
        Args:
            broker_host: MQTT代理服务器地址
            broker_port: MQTT代理服务器端口
            username: MQTT用户名
            password: MQTT密码
        """
        # MQTT配置
        self.broker_host = broker_host or MQTT_CONFIG["broker_host"]
        self.broker_port = broker_port or MQTT_CONFIG["broker_port"]
        self.username = username or MQTT_CONFIG["username"]
        self.password = password or MQTT_CONFIG["password"]
        self.keepalive = MQTT_CONFIG["keepalive"]
        self.qos = MQTT_CONFIG["qos"]
        
        # 设备配置
        self.device_config = DEVICE_CONFIG
        self.device_id_prefixes = self.device_config["device_id_prefixes"]
        self.device_id_pattern = self.device_config["device_id_pattern"]
        self.data_topic_patterns = self.device_config.get(
            "data_topic_patterns",
            [self.device_config["data_topic_pattern"]]
        )
        self.command_topic_template = self.device_config["command_topic_template"]
        
        # 更新指令配置
        self.update_command_message = self.device_config["update_command_message"]
        self.update_command_qos = self.device_config["update_command_qos"]
        
        # 更新设备管理配置
        self.update_device_management_config = self.device_config["update_device_management"]
        self.update_devices_file = self.update_device_management_config["record_file"]
        self.prevent_duplicate = self.update_device_management_config["prevent_duplicate"]
        self.auto_save = self.update_device_management_config["auto_save"]
        
        # 发送间隔配置
        self.send_timing_config = self.device_config["send_timing"]
        
        # MQTT客户端
        self.client = None
        self.connected = False
        self.reconnect_attempts = 0
        self.max_reconnect_attempts = 5
        
        # 已发送更新指令的设备集合
        self.update_sent_devices = set()
        
        # 加载已发送更新指令的设备记录
        self.load_update_sent_devices()
        
        # 启动MQTT连接
        self.connect_mqtt()
    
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
            logger.info(f"更新指令控制器尝试重连 ({self.reconnect_attempts}/{self.max_reconnect_attempts})")
            try:
                self.client.reconnect()
            except Exception as e:
                logger.error(f"更新指令控制器重连失败: {e}")
        else:
            logger.error("更新指令控制器重连次数超限，停止重连")
    
    def connect_mqtt(self):
        """连接到MQTT代理服务器"""
        try:
            logger.info(f"更新指令控制器正在连接到MQTT代理服务器: {self.broker_host}:{self.broker_port}")
            
            # 创建MQTT客户端
            self.client = mqtt_client.Client()
            
            # 设置认证信息
            if self.username and self.password:
                self.client.username_pw_set(self.username, self.password)
            
            # 设置回调函数
            self.client.on_connect = self.on_connect
            self.client.on_disconnect = self.on_disconnect
            self.client.on_message = self.on_message
            
            # 连接到MQTT代理服务器
            self.client.connect(self.broker_host, self.broker_port, self.keepalive)
            
            # 启动网络循环
            self.client.loop_start()
            
        except Exception as e:
            logger.error(f"连接MQTT代理服务器失败: {e}")
            raise
    
    def on_connect(self, client, userdata, flags, rc):
        """MQTT连接回调函数"""
        if rc == 0:
            self.connected = True
            self.reconnect_attempts = 0
            logger.info("更新指令控制器MQTT连接成功")
            
            # 订阅设备数据topic
            self.subscribe_to_device_topics()
        else:
            self.connected = False
            logger.error(f"更新指令控制器MQTT连接失败，错误代码: {rc}")
    
    def on_disconnect(self, client, userdata, rc):
        """MQTT断开连接回调函数"""
        self.connected = False
        if rc != 0:
            logger.warning(f"更新指令控制器MQTT连接意外断开，rc={rc}")
            # 尝试重连
            self.attempt_reconnect()
        else:
            logger.info("更新指令控制器MQTT连接已断开")
    
    def on_message(self, client, userdata, msg):
        """MQTT消息接收回调函数"""
        try:
            topic = msg.topic
            payload = msg.payload.decode('utf-8')
            
            # 从topic中提取设备ID
            device_id = self.extract_device_id_from_topic(topic)
            if device_id:
                logger.info(f"收到MQTT消息 - Topic: {topic}")
                # 处理设备数据
                self.handle_device_data(device_id, payload)
            # 不符合目标设备ID规则的topic直接忽略，不记录日志
                
        except Exception as e:
            logger.error(f"处理MQTT消息时发生错误: {e}")
    
    def extract_device_id_from_topic(self, topic):
        """从topic中提取设备ID"""
        try:
            # 从topic中提取设备ID部分
            # topic格式: dt/V01/GPRSV2//BATT/设备ID
            parts = topic.split('/')
            if len(parts) >= 5:
                device_id = parts[-1]  # 最后一部分是设备ID
                
                # 验证设备ID格式
                import re
                if re.match(self.device_id_pattern, device_id):
                    return device_id
                # 不符合目标设备ID规则，静默忽略
            
            return None
        except Exception as e:
            logger.error(f"提取设备ID失败: {e}")
            return None
    
    def subscribe_to_device_topics(self):
        """订阅设备数据topic"""
        try:
            if self.connected:
                # 订阅设备数据topic
                for topic_pattern in self.data_topic_patterns:
                    result = self.client.subscribe(topic_pattern, qos=self.qos)
                    if result[0] == 0:
                        logger.info(f"更新指令控制器订阅设备数据topic成功: {topic_pattern}")
                    else:
                        logger.error(f"更新指令控制器订阅设备数据topic失败: {topic_pattern}")
            else:
                logger.error("更新指令控制器订阅设备数据topic失败: MQTT未连接")
        except Exception as e:
            logger.error(f"订阅设备数据topic时发生错误: {e}")
    
    def handle_device_data(self, device_id: str, data: str):
        """
        处理设备数据并发送更新指令
        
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
                    # 检查是否已经向该设备发送过更新指令
                    if not self.prevent_duplicate or device_id not in self.update_sent_devices:
                        # 发送更新指令到对应设备
                        self.send_update_command_to_device(device_id)
                    else:
                        logger.info(f"设备 {device_id} 已经发送过更新指令，跳过")
                else:
                    logger.info(f"设备 {device_id} 不符合条件，跳过更新指令下发")
                    
            except json.JSONDecodeError as e:
                logger.error(f"解析设备 {device_id} 的JSON数据失败: {e}")
                logger.error(f"原始数据: {data}")
            except Exception as e:
                logger.error(f"处理设备 {device_id} 数据时发生错误: {e}")
            
        except Exception as e:
            logger.error(f"处理设备 {device_id} 数据时发生错误: {e}")
    
    def check_device_conditions(self, device_id: str, json_data: dict) -> bool:
        """
        检查设备是否符合发送更新指令的条件
        
        Args:
            device_id: 设备ID
            json_data: 设备数据JSON
            
        Returns:
            bool: 是否符合条件
        """
        try:
            # 检查设备ID格式
            import re
            if not re.match(self.device_id_pattern, device_id):
                logger.warning(f"设备ID格式不正确: {device_id}")
                return False
            
            # 检查版本条件（如果启用）
            if self.device_config["version_check"]["enabled"]:
                if not self.check_version_condition(json_data):
                    return False
            
            # 检查其他条件（如果启用）
            if self.device_config["additional_checks"]["enabled"]:
                if not self.check_additional_conditions(json_data):
                    return False
            
            return True
            
        except Exception as e:
            logger.error(f"检查设备条件时发生错误: {e}")
            return False
    
    def check_version_condition(self, json_data: dict) -> bool:
        """检查版本条件"""
        try:
            version_config = self.device_config["version_check"]
            field_path = version_config["field_path"]
            target_version = version_config["target_version"]
            operator = version_config["operator"]
            
            # 从JSON数据中提取版本信息
            current_version = self.extract_field_value(json_data, field_path)
            if current_version is None:
                logger.warning(f"无法从数据中提取版本信息: {field_path}")
                return False
            
            # 比较版本
            if operator == "equals":
                return current_version == target_version
            elif operator == "greater_than":
                return current_version > target_version
            elif operator == "less_than":
                return current_version < target_version
            elif operator == "contains":
                return target_version in current_version
            else:
                logger.warning(f"不支持的比较操作符: {operator}")
                return False
                
        except Exception as e:
            logger.error(f"检查版本条件时发生错误: {e}")
            return False
    
    def check_additional_conditions(self, json_data: dict) -> bool:
        """检查其他条件"""
        try:
            checks = self.device_config["additional_checks"]["checks"]
            
            for check in checks:
                field_path = check["field_path"]
                operator = check["operator"]
                value = check["value"]
                
                # 从JSON数据中提取字段值
                field_value = self.extract_field_value(json_data, field_path)
                if field_value is None:
                    logger.warning(f"无法从数据中提取字段值: {field_path}")
                    return False
                
                # 比较字段值
                if operator == "equals":
                    if field_value != value:
                        return False
                elif operator == "greater_than":
                    if field_value <= value:
                        return False
                elif operator == "less_than":
                    if field_value >= value:
                        return False
                elif operator == "contains":
                    if value not in field_value:
                        return False
                else:
                    logger.warning(f"不支持的比较操作符: {operator}")
                    return False
            
            return True
            
        except Exception as e:
            logger.error(f"检查其他条件时发生错误: {e}")
            return False
    
    def extract_field_value(self, json_data: dict, field_path: str):
        """从JSON数据中提取字段值"""
        try:
            # 支持点号分隔的字段路径，如 "att.frmv"
            parts = field_path.split('.')
            value = json_data
            
            for part in parts:
                if isinstance(value, dict) and part in value:
                    value = value[part]
                else:
                    return None
            
            return value
            
        except Exception as e:
            logger.error(f"提取字段值时发生错误: {e}")
            return None
    
    def send_update_command_to_device(self, device_id: str):
        """
        发送更新指令到指定设备
        
        Args:
            device_id: 设备ID
        """
        try:
            if not self.connected:
                logger.error("MQTT未连接，无法发送更新指令")
                return False
            
            # 检查是否需要延迟发送
            if self.send_timing_config["enable_delay"]:
                delay = self.send_timing_config["update_delay"]
                if self.send_timing_config["random_delay_range"] > 0:
                    import random
                    random_delay = random.uniform(0, self.send_timing_config["random_delay_range"])
                    delay += random_delay
                
                if delay > 0:
                    logger.info(f"更新指令控制器延迟 {delay:.2f} 秒后发送指令到设备 {device_id}")
                    time.sleep(delay)
            
            # 构建指令topic
            command_topic = self.command_topic_template.format(device_id)
            
            # 发送更新指令
            result = self.client.publish(
                command_topic, 
                self.update_command_message, 
                qos=self.update_command_qos
            )
            
            if result.rc == 0:
                logger.info(f"更新指令发送成功: {device_id} -> {command_topic}")
                logger.info(f"更新指令内容: {self.update_command_message}")
                
                # 记录已发送更新指令的设备
                self.update_sent_devices.add(device_id)
                
                # 自动保存记录
                if self.auto_save:
                    self.save_update_sent_devices()
                
                return True
            else:
                logger.error(f"更新指令发送失败: {device_id}, 错误代码: {result.rc}")
                return False
                
        except Exception as e:
            logger.error(f"发送更新指令时发生错误: {e}")
            return False
    
    def load_update_sent_devices(self):
        """加载已发送更新指令的设备ID记录"""
        try:
            with open(self.update_devices_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
                sent_devices = data.get('sent_devices')
                if isinstance(sent_devices, list):
                    self.update_sent_devices = set(sent_devices)
                else:
                    batch_devices = []
                    for batch in data.get('batches', []):
                        batch_devices.extend(batch.get('device_ids', []))
                    self.update_sent_devices = set(batch_devices)
                logger.info(f"加载更新设备ID记录成功: {len(self.update_sent_devices)} 个设备")
        except FileNotFoundError:
            logger.info(f"更新设备ID记录文件不存在，将创建新文件: {self.update_devices_file}")
            self.update_sent_devices = set()
        except Exception as e:
            logger.error(f"加载更新设备ID记录文件失败: {e}")
            self.update_sent_devices = set()

    def get_grouped_devices(self):
        """获取按批次分组并排序后的设备列表"""
        grouped_devices = {}

        for prefix in self.device_id_prefixes:
            grouped_devices[prefix] = [
                device_id for device_id in self.get_sorted_devices()
                if device_id.startswith(prefix)
            ]

        return grouped_devices

    def build_update_record(self):
        """构建按批次分组的更新设备记录"""
        grouped_devices = self.get_grouped_devices()
        batches = []
        flat_devices = []

        for index, prefix in enumerate(self.device_id_prefixes, start=1):
            devices = grouped_devices.get(prefix, [])
            batches.append({
                'batch_name': f'第{index}批',
                'prefix': prefix,
                'updated_count': len(devices),
                'device_ids': devices
            })
            flat_devices.extend(devices)

        return {
            'batches': batches,
            'sent_devices': flat_devices,
            'last_updated': time.strftime('%Y-%m-%d %H:%M:%S'),
            'total_count': len(self.update_sent_devices),
            'sorted_by': 'batch_and_suffix',
            'description': '按十个批次分组展示的更新设备列表'
        }
    
    def save_update_sent_devices(self):
        """保存已发送更新指令的设备ID到文件"""
        try:
            data = self.build_update_record()
            with open(self.update_devices_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            logger.info(f"已保存 {len(self.update_sent_devices)} 个更新设备ID到文件: {self.update_devices_file}")
        except Exception as e:
            logger.error(f"保存更新设备ID记录文件失败: {e}")
    
    def get_sorted_devices(self):
        """获取按批次和编号排序的设备列表"""
        def get_sort_key(device_id):
            """获取排序键：(批次索引, 编号)"""
            try:
                # 使用配置中的前缀列表
                prefixes = self.device_config["device_id_prefixes"]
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
        sorted_devices = sorted(list(self.update_sent_devices), key=get_sort_key)
        return sorted_devices
    
    def clear_update_sent_devices(self):
        """清除所有已发送更新指令的设备ID记录"""
        self.update_sent_devices.clear()
        if self.auto_save:
            self.save_update_sent_devices()
        logger.info("已清除所有更新设备ID记录")
    
    def get_update_statistics(self):
        """获取更新设备统计信息"""
        try:
            stats = {
                'total_devices': len(self.update_sent_devices),
                'last_updated': time.strftime('%Y-%m-%d %H:%M:%S'),
                'by_batch': {}
            }
            
            # 按批次统计
            for prefix in self.device_id_prefixes:
                batch_devices = [d for d in self.update_sent_devices if d.startswith(prefix)]
                stats['by_batch'][prefix] = len(batch_devices)
            
            return stats
        except Exception as e:
            logger.error(f"获取更新统计信息时发生错误: {e}")
            return None
    
    def stop(self):
        """停止MQTT更新控制器"""
        try:
            if self.client:
                self.client.loop_stop()
                self.client.disconnect()
                logger.info("MQTT更新控制器已停止")
        except Exception as e:
            logger.error(f"停止MQTT更新控制器时发生错误: {e}")

def main():
    """主函数"""
    try:
        logger.info("启动MQTT设备更新控制器...")
        
        # 创建MQTT更新控制器
        controller = MQTTUpdateController()
        
        # 保持程序运行
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            logger.info("收到停止信号，正在关闭程序...")
            controller.stop()
            
    except Exception as e:
        logger.error(f"程序运行失败: {e}")
        raise

if __name__ == "__main__":
    main()

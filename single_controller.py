#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
单控制器启动脚本
可以选择启动原始指令控制器或更新指令控制器
"""

import logging
import signal
import sys
import time
import argparse
from datetime import datetime
from mqtt_device_controller import MQTTDeviceController
from mqtt_update_controller import MQTTUpdateController
from config import LOG_CONFIG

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

class SingleController:
    def __init__(self, controller_type):
        """
        初始化单控制器
        
        Args:
            controller_type: 控制器类型 ('original' 或 'update')
        """
        self.controller_type = controller_type
        self.controller = None
        self.running = False
        
        # 设置信号处理
        signal.signal(signal.SIGINT, self.signal_handler)
        signal.signal(signal.SIGTERM, self.signal_handler)
    
    def signal_handler(self, signum, frame):
        """信号处理函数"""
        logger.info(f"收到信号 {signum}，正在停止程序...")
        self.stop()
        sys.exit(0)
    
    def start(self):
        """启动单控制器"""
        try:
            controller_name = "原始指令控制器" if self.controller_type == "original" else "更新指令控制器"
            logger.info(f"🚀 启动{controller_name}...")
            logger.info("=" * 60)
            
            # 根据类型启动对应的控制器
            if self.controller_type == "original":
                self.controller = MQTTDeviceController()
            elif self.controller_type == "update":
                self.controller = MQTTUpdateController()
            else:
                raise ValueError(f"不支持的控制器类型: {self.controller_type}")
            
            # 等待一下确保连接成功
            time.sleep(2)
            
            self.running = True
            logger.info(f"✅ {controller_name}启动成功！")
            logger.info("=" * 60)
            logger.info("📋 控制器状态:")
            logger.info(f"   控制器类型: {controller_name}")
            logger.info(f"   运行状态: {'运行中' if self.controller else '未启动'}")
            logger.info("=" * 60)
            
            # 保持程序运行
            self.keep_running()
            
        except Exception as e:
            logger.error(f"启动{controller_name}失败: {e}")
            self.stop()
            raise
    
    def keep_running(self):
        """保持程序运行"""
        try:
            while self.running:
                time.sleep(1)
                
                # 定期检查控制器状态
                if self.controller and hasattr(self.controller, 'connected') and not self.controller.connected:
                    controller_name = "原始指令控制器" if self.controller_type == "original" else "更新指令控制器"
                    logger.warning(f"{controller_name}连接断开")
                    
        except KeyboardInterrupt:
            logger.info("收到键盘中断信号，正在停止程序...")
            self.stop()
    
    def stop(self):
        """停止单控制器"""
        try:
            controller_name = "原始指令控制器" if self.controller_type == "original" else "更新指令控制器"
            logger.info(f"🛑 正在停止{controller_name}...")
            self.running = False
            
            if self.controller:
                logger.info(f"停止{controller_name}...")
                self.controller.stop()
            
            logger.info(f"✅ {controller_name}已停止")
            
        except Exception as e:
            logger.error(f"停止{controller_name}时发生错误: {e}")
    
    def get_status(self):
        """获取控制器状态"""
        controller_name = "原始指令控制器" if self.controller_type == "original" else "更新指令控制器"
        
        status = {
            'running': self.running,
            'controller_type': self.controller_type,
            'controller_name': controller_name,
            'connected': getattr(self.controller, 'connected', False) if self.controller else False,
            'device_count': 0
        }
        
        # 获取设备数量
        if self.controller:
            if self.controller_type == "original":
                status['device_count'] = len(self.controller.sent_devices) if hasattr(self.controller, 'sent_devices') else 0
            elif self.controller_type == "update":
                status['device_count'] = len(self.controller.update_sent_devices) if hasattr(self.controller, 'update_sent_devices') else 0
        
        return status

def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='单控制器启动脚本')
    parser.add_argument('--type', '-t', 
                       choices=['original', 'update'], 
                       default='original',
                       help='控制器类型: original(原始指令) 或 update(更新指令)')
    parser.add_argument('--status', '-s', 
                       action='store_true',
                       help='显示控制器状态信息')
    
    args = parser.parse_args()
    
    try:
        # 创建单控制器
        single_controller = SingleController(args.type)
        
        if args.status:
            # 显示状态信息
            status = single_controller.get_status()
            print(f"控制器类型: {status['controller_name']}")
            print(f"运行状态: {'运行中' if status['running'] else '未运行'}")
            print(f"连接状态: {'已连接' if status['connected'] else '未连接'}")
            print(f"设备数量: {status['device_count']}")
            return
        
        # 启动单控制器
        single_controller.start()
        
    except Exception as e:
        logger.error(f"程序运行失败: {e}")
        return 1
    
    return 0

if __name__ == "__main__":
    exit(main())

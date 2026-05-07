#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
双指令控制器
同时运行原始指令控制器和更新指令控制器
"""

import logging
import threading
import time
import signal
import sys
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

class DualController:
    def __init__(self):
        """初始化双控制器"""
        self.original_controller = None
        self.update_controller = None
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
        """启动双控制器"""
        try:
            logger.info("🚀 启动双指令控制器...")
            logger.info("=" * 60)
            
            # 启动原始指令控制器
            logger.info("📡 启动原始指令控制器...")
            self.original_controller = MQTTDeviceController()
            
            # 等待一下确保连接成功
            time.sleep(2)
            
            # 启动更新指令控制器
            logger.info("🔄 启动更新指令控制器...")
            self.update_controller = MQTTUpdateController()
            
            # 等待一下确保连接成功
            time.sleep(2)
            
            self.running = True
            logger.info("✅ 双指令控制器启动成功！")
            logger.info("=" * 60)
            logger.info("📋 控制器状态:")
            logger.info(f"   原始指令控制器: {'运行中' if self.original_controller else '未启动'}")
            logger.info(f"   更新指令控制器: {'运行中' if self.update_controller else '未启动'}")
            logger.info("=" * 60)
            
            # 保持程序运行
            self.keep_running()
            
        except Exception as e:
            logger.error(f"启动双控制器失败: {e}")
            self.stop()
            raise
    
    def keep_running(self):
        """保持程序运行"""
        try:
            while self.running:
                time.sleep(1)
                
                # 定期检查控制器状态
                if self.original_controller and hasattr(self.original_controller, 'connected') and not self.original_controller.connected:
                    logger.warning("原始指令控制器连接断开")
                
                if self.update_controller and hasattr(self.update_controller, 'connected') and not self.update_controller.connected:
                    logger.warning("更新指令控制器连接断开")
                    
        except KeyboardInterrupt:
            logger.info("收到键盘中断信号，正在停止程序...")
            self.stop()
    
    def stop(self):
        """停止双控制器"""
        try:
            logger.info("🛑 正在停止双指令控制器...")
            self.running = False
            
            if self.update_controller:
                logger.info("停止更新指令控制器...")
                self.update_controller.stop()
            
            if self.original_controller:
                logger.info("停止原始指令控制器...")
                self.original_controller.stop()
            
            logger.info("✅ 双指令控制器已停止")
            
        except Exception as e:
            logger.error(f"停止双控制器时发生错误: {e}")
    
    def get_status(self):
        """获取控制器状态"""
        status = {
            'running': self.running,
            'original_controller': {
                'running': self.original_controller is not None,
                'connected': getattr(self.original_controller, 'connected', False) if self.original_controller else False,
                'device_count': len(self.original_controller.sent_devices) if self.original_controller else 0
            },
            'update_controller': {
                'running': self.update_controller is not None,
                'connected': getattr(self.update_controller, 'connected', False) if self.update_controller else False,
                'device_count': len(self.update_controller.update_sent_devices) if self.update_controller else 0
            }
        }
        return status

def main():
    """主函数"""
    try:
        # 创建双控制器
        dual_controller = DualController()
        
        # 启动双控制器
        dual_controller.start()
        
    except Exception as e:
        logger.error(f"程序运行失败: {e}")
        raise

if __name__ == "__main__":
    main()

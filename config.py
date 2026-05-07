#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
MQTT设备控制器配置文件
"""

import os
import re

# MQTT服务器配置（支持环境变量覆盖）
MQTT_CONFIG = {
    "broker_host": os.getenv("MQTT_BROKER_HOST", "mqtt.omnivoltaic.com"),
    "broker_port": int(os.getenv("MQTT_BROKER_PORT", "1883")),
    "username": os.getenv("MQTT_USERNAME", "Admin"),
    "password": os.getenv("MQTT_PASSWORD", "7xzUV@MT"),
    "keepalive": int(os.getenv("MQTT_KEEPALIVE", "60")),
    "qos": int(os.getenv("MQTT_QOS", "1"))
}

# 设备前缀列表（支持环境变量覆盖，逗号分隔）
_default_prefixes = "B072452510,B0721H2509,B072302510,B0721H2603,B072452604,B072452603,B072452601,B0721H2512,B072302601,B072302603"
_device_prefixes = [p.strip() for p in os.getenv("DEVICE_PREFIXES", _default_prefixes).split(",") if p.strip()]
_device_suffix_length = int(os.getenv("DEVICE_SUFFIX_LENGTH", "4"))

# 动态生成设备ID正则表达式
_device_pattern_parts = [f"{re.escape(p)}\\d{{{_device_suffix_length}}}" for p in _device_prefixes]
_device_id_pattern = r"^(" + "|".join(_device_pattern_parts) + r")$"

# 设备配置
DEVICE_CONFIG = {
    # 设备匹配配置
    "device_id_prefixes": _device_prefixes,
    "device_id_suffix_length": _device_suffix_length,
    "device_id_pattern": _device_id_pattern,
    
    # Topic配置
    "data_topic_patterns": [
        "dt/V01/GPRSV2/+/BATT/+",   # 中间层级有值
        "dt/V01/GPRSV2//BATT/+"     # 中间层级为空
    ],
    "data_topic_pattern": "dt/V01/GPRSV2/+/BATT/+",  # 默认设备数据topic模式
    "command_topic_template": "cmd/V01/GPRSV2//BATT/{}",  # 指令topic模板
    
    # 指令配置
    "command_message": "{\"set\":{\"napn\": \"data.apn.name  \"}}",  # 固定指令内容
    "command_qos": 1,  # 指令发送QoS等级
    
    # 更新指令配置
    "update_command_message": "{\"set\":{\"updata\":\"ftp://esther_liao:oves1234@ftp.omnivoltaic.com:2021/1/bat_app_v107.bin\"}}",  # 更新指令内容
    "update_command_qos": 1,  # 更新指令发送QoS等级
    
    # 版本判断配置
    "version_check": {
        "enabled": False,  # 是否启用版本检查
        "field_path": "att.frmv",  # 版本字段路径 (JSON路径)
        "target_version": "2.2.2",  # 目标版本号
        "operator": "equals",  # 比较操作符: equals, greater_than, less_than, contains
    },
    
    # 其他判断条件配置
    "additional_checks": {
        "enabled": False,  # 是否启用额外检查
        "checks": [
            # 示例：可以添加更多判断条件
            # {
            #     "field_path": "sts.gpss",
            #     "operator": "greater_than",
            #     "value": 3,
            #     "description": "GPS信号强度大于3"
            # }
        ]
    },
    
    # 设备管理配置
    "device_management": {
        "prevent_duplicate": True,  # 是否防止重复发送
        "record_file": os.getenv("RECORD_FILE", "sent_devices.json"),  # 设备记录文件
        "auto_save": True,  # 是否自动保存记录
        "sort_by_suffix": True,  # 是否按后缀排序
    },

    # 更新设备管理配置
    "update_device_management": {
        "prevent_duplicate": True,  # 是否防止重复发送
        "record_file": os.getenv("UPDATE_RECORD_FILE", "update_sent_devices.json"),  # 更新设备记录文件
        "auto_save": True,  # 是否自动保存记录
        "sort_by_suffix": True,  # 是否按后缀排序
    },
    
    # 发送间隔配置
    "send_timing": {
        "enable_delay": True,  # 是否启用发送延迟
        "original_delay": 0,  # 原始指令发送延迟（秒）
        "update_delay": 0,  # 更新指令发送延迟（秒）
        "random_delay_range": 2,  # 随机延迟范围（秒），0表示不启用随机延迟
    }
}

# 日志配置
LOG_CONFIG = {
    "level": os.getenv("LOG_LEVEL", "INFO"),  # 日志级别: DEBUG, INFO, WARNING, ERROR
    "file": os.getenv("LOG_FILE", "mqtt_controller.log"),  # 日志文件名
    "format": "%(asctime)s - %(levelname)s - %(message)s",
    "max_size": 10 * 1024 * 1024,  # 单个日志文件最大大小 (10MB)
    "backup_count": 5,  # 保留的日志文件数量
    "enable_rotation": True,  # 是否启用日志轮转
    "cleanup_days": 30,  # 清理多少天前的日志文件
}

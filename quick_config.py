#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
快速配置修改脚本
"""

import sys
import json
from config import DEVICE_CONFIG

def quick_change_device_prefix():
    """快速修改设备ID前缀"""
    if len(sys.argv) < 3:
        print("用法: python quick_config.py device_prefix <新前缀>")
        print("示例: python quick_config.py device_prefix TXEX251015")
        return
    
    new_prefix = sys.argv[2]
    old_prefix = DEVICE_CONFIG['device_id_prefix']
    
    # 更新配置
    DEVICE_CONFIG['device_id_prefix'] = new_prefix
    suffix_length = DEVICE_CONFIG['device_id_suffix_length']
    DEVICE_CONFIG['device_id_pattern'] = f"^{new_prefix}\\d{{{suffix_length},{suffix_length+1}}}$"
    
    print(f"✅ 设备ID前缀已从 {old_prefix} 修改为 {new_prefix}")
    print(f"✅ 设备ID模式已更新为: {DEVICE_CONFIG['device_id_pattern']}")

def quick_change_command():
    """快速修改指令内容"""
    if len(sys.argv) < 3:
        print("用法: python quick_config.py command <新指令>")
        print("示例: python quick_config.py command 8888")
        return
    
    new_command = sys.argv[2]
    old_command = DEVICE_CONFIG['command_message']
    
    # 更新配置
    DEVICE_CONFIG['command_message'] = new_command
    
    print(f"✅ 指令内容已从 {old_command} 修改为 {new_command}")

def quick_change_version():
    """快速修改目标版本"""
    if len(sys.argv) < 3:
        print("用法: python quick_config.py version <新版本>")
        print("示例: python quick_config.py version 3.0.0")
        return
    
    new_version = sys.argv[2]
    old_version = DEVICE_CONFIG['version_check']['target_version']
    
    # 更新配置
    DEVICE_CONFIG['version_check']['target_version'] = new_version
    
    print(f"✅ 目标版本已从 {old_version} 修改为 {new_version}")

def quick_change_field():
    """快速修改版本字段"""
    if len(sys.argv) < 3:
        print("用法: python quick_config.py field <新字段路径>")
        print("示例: python quick_config.py field sts.version")
        return
    
    new_field = sys.argv[2]
    old_field = DEVICE_CONFIG['version_check']['field_path']
    
    # 更新配置
    DEVICE_CONFIG['version_check']['field_path'] = new_field
    
    print(f"✅ 版本字段已从 {old_field} 修改为 {new_field}")

def quick_change_operator():
    """快速修改比较操作符"""
    if len(sys.argv) < 3:
        print("用法: python quick_config.py operator <新操作符>")
        print("可用操作符: equals, greater_than, less_than, contains")
        print("示例: python quick_config.py operator greater_than")
        return
    
    new_operator = sys.argv[2]
    if new_operator not in ['equals', 'greater_than', 'less_than', 'contains']:
        print("❌ 无效的操作符，可用: equals, greater_than, less_than, contains")
        return
    
    old_operator = DEVICE_CONFIG['version_check']['operator']
    
    # 更新配置
    DEVICE_CONFIG['version_check']['operator'] = new_operator
    
    print(f"✅ 比较操作符已从 {old_operator} 修改为 {new_operator}")

def show_current():
    """显示当前配置"""
    print("📋 当前关键配置:")
    if 'device_id_prefixes' in DEVICE_CONFIG:
        print(f"  设备ID前缀: {DEVICE_CONFIG['device_id_prefixes']}")
    else:
        print(f"  设备ID前缀: {DEVICE_CONFIG.get('device_id_prefix', 'N/A')}")
    print(f"  指令内容: {DEVICE_CONFIG['command_message']}")
    print(f"  版本字段: {DEVICE_CONFIG['version_check']['field_path']}")
    print(f"  目标版本: {DEVICE_CONFIG['version_check']['target_version']}")
    print(f"  比较操作: {DEVICE_CONFIG['version_check']['operator']}")

def main():
    """主函数"""
    if len(sys.argv) < 2:
        print("⚡ 快速配置修改工具")
        print("=" * 50)
        print("用法:")
        print("  python quick_config.py device_prefix <前缀>  - 修改设备ID前缀")
        print("  python quick_config.py command <指令>        - 修改指令内容")
        print("  python quick_config.py version <版本>        - 修改目标版本")
        print("  python quick_config.py field <字段路径>      - 修改版本字段")
        print("  python quick_config.py operator <操作符>     - 修改比较操作符")
        print("  python quick_config.py show                  - 显示当前配置")
        print("  python quick_config.py help                  - 显示帮助信息")
        print()
        print("示例:")
        print("  python quick_config.py device_prefix TXEX251015")
        print("  python quick_config.py command 8888")
        print("  python quick_config.py version 3.0.0")
        print("  python quick_config.py field sts.version")
        print("  python quick_config.py operator greater_than")
        return
    
    command = sys.argv[1].lower()
    
    if command == "device_prefix":
        quick_change_device_prefix()
    elif command == "command":
        quick_change_command()
    elif command == "version":
        quick_change_version()
    elif command == "field":
        quick_change_field()
    elif command == "operator":
        quick_change_operator()
    elif command == "show":
        show_current()
    elif command == "help":
        print("⚡ 快速配置修改工具帮助")
        print("=" * 50)
        print("这个工具可以快速修改常用的配置参数，无需交互式操作。")
        print()
        print("支持的配置项:")
        print("  device_prefix - 设备ID前缀 (如: TXEX251014)")
        print("  command       - 指令内容 (如: 5555)")
        print("  version       - 目标版本 (如: 2.2.2)")
        print("  field         - 版本字段路径 (如: att.frmv)")
        print("  operator      - 比较操作符 (equals/greater_than/less_than/contains)")
        print()
        print("注意事项:")
        print("  - 修改后需要重启程序才能生效")
        print("  - 使用 'python config_manager.py save' 保存配置到文件")
        print("  - 使用 'python config_manager.py show' 查看完整配置")
    else:
        print(f"❌ 未知命令: {command}")
        print("使用 'python quick_config.py help' 查看帮助信息")

if __name__ == "__main__":
    main()

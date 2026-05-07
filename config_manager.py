#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
配置管理工具
"""

import json
import os
import sys
from datetime import datetime
from config import MQTT_CONFIG, DEVICE_CONFIG, LOG_CONFIG

def show_config():
    """显示当前配置"""
    print("⚙️ 当前配置信息")
    print("=" * 80)
    
    # MQTT配置
    print("📡 MQTT服务器配置:")
    print(f"  主机: {MQTT_CONFIG['broker_host']}")
    print(f"  端口: {MQTT_CONFIG['broker_port']}")
    print(f"  用户名: {MQTT_CONFIG['username']}")
    print(f"  QoS: {MQTT_CONFIG['qos']}")
    print()
    
    # 设备配置
    print("📱 设备配置:")
    if 'device_id_prefixes' in DEVICE_CONFIG:
        print(f"  设备ID前缀: {DEVICE_CONFIG['device_id_prefixes']}")
    else:
        print(f"  设备ID前缀: {DEVICE_CONFIG.get('device_id_prefix', 'N/A')}")
    print(f"  设备ID模式: {DEVICE_CONFIG['device_id_pattern']}")
    print(f"  数据Topic: {DEVICE_CONFIG['data_topic_pattern']}")
    print(f"  指令Topic模板: {DEVICE_CONFIG['command_topic_template']}")
    print(f"  指令内容: {DEVICE_CONFIG['command_message']}")
    print(f"  指令QoS: {DEVICE_CONFIG['command_qos']}")
    print()
    
    # 版本检查配置
    print("🔍 版本检查配置:")
    version_check = DEVICE_CONFIG['version_check']
    print(f"  启用: {version_check['enabled']}")
    print(f"  字段路径: {version_check['field_path']}")
    print(f"  目标版本: {version_check['target_version']}")
    print(f"  比较操作: {version_check['operator']}")
    print()
    
    # 额外检查配置
    print("➕ 额外检查配置:")
    additional_checks = DEVICE_CONFIG['additional_checks']
    print(f"  启用: {additional_checks['enabled']}")
    if additional_checks['enabled'] and additional_checks['checks']:
        for i, check in enumerate(additional_checks['checks'], 1):
            desc = check.get('description', f"{check['field_path']} {check['operator']} {check['value']}")
            print(f"  检查 {i}: {desc}")
    else:
        print("  无额外检查条件")
    print()
    
    # 设备管理配置
    print("💾 设备管理配置:")
    device_mgmt = DEVICE_CONFIG['device_management']
    print(f"  防重复发送: {device_mgmt['prevent_duplicate']}")
    print(f"  记录文件: {device_mgmt['record_file']}")
    print(f"  自动保存: {device_mgmt['auto_save']}")
    print(f"  按后缀排序: {device_mgmt['sort_by_suffix']}")
    print()
    
    # 日志配置
    print("📝 日志配置:")
    print(f"  级别: {LOG_CONFIG['level']}")
    print(f"  文件: {LOG_CONFIG['file']}")
    print(f"  最大大小: {LOG_CONFIG['max_size'] // (1024*1024)}MB")
    print(f"  备份数量: {LOG_CONFIG['backup_count']}")
    print(f"  启用轮转: {LOG_CONFIG['enable_rotation']}")
    print(f"  清理天数: {LOG_CONFIG['cleanup_days']}")

def update_config():
    """交互式更新配置"""
    print("🔧 配置更新工具")
    print("=" * 50)
    print("选择要修改的配置项:")
    print("1. 设备ID前缀")
    print("2. 指令内容")
    print("3. 版本检查字段")
    print("4. 目标版本号")
    print("5. 比较操作符")
    print("6. 添加额外检查条件")
    print("7. 修改Topic配置")
    print("0. 退出")
    
    choice = input("\n请选择 (0-7): ").strip()
    
    if choice == "0":
        return
    elif choice == "1":
        update_device_prefix()
    elif choice == "2":
        update_command_message()
    elif choice == "3":
        update_version_field()
    elif choice == "4":
        update_target_version()
    elif choice == "5":
        update_operator()
    elif choice == "6":
        update_additional_checks()
    elif choice == "7":
        update_topic_config()
    else:
        print("❌ 无效选择")

def update_device_prefix():
    """更新设备ID前缀"""
    current = DEVICE_CONFIG['device_id_prefix']
    print(f"当前设备ID前缀: {current}")
    new_prefix = input("输入新的设备ID前缀: ").strip()
    
    if new_prefix:
        # 更新配置
        DEVICE_CONFIG['device_id_prefix'] = new_prefix
        # 重新生成正则表达式
        suffix_length = DEVICE_CONFIG['device_id_suffix_length']
        DEVICE_CONFIG['device_id_pattern'] = f"^{new_prefix}\\d{{{suffix_length},{suffix_length+1}}}$"
        print(f"✅ 设备ID前缀已更新为: {new_prefix}")
        print(f"✅ 设备ID模式已更新为: {DEVICE_CONFIG['device_id_pattern']}")
    else:
        print("❌ 前缀不能为空")

def update_command_message():
    """更新指令内容"""
    current = DEVICE_CONFIG['command_message']
    print(f"当前指令内容: {current}")
    new_message = input("输入新的指令内容: ").strip()
    
    if new_message:
        DEVICE_CONFIG['command_message'] = new_message
        print(f"✅ 指令内容已更新为: {new_message}")
    else:
        print("❌ 指令内容不能为空")

def update_version_field():
    """更新版本检查字段"""
    current = DEVICE_CONFIG['version_check']['field_path']
    print(f"当前版本字段路径: {current}")
    print("示例: att.frmv, sts.version, data.fw_version")
    new_field = input("输入新的字段路径: ").strip()
    
    if new_field:
        DEVICE_CONFIG['version_check']['field_path'] = new_field
        print(f"✅ 版本字段路径已更新为: {new_field}")
    else:
        print("❌ 字段路径不能为空")

def update_target_version():
    """更新目标版本号"""
    current = DEVICE_CONFIG['version_check']['target_version']
    print(f"当前目标版本: {current}")
    new_version = input("输入新的目标版本: ").strip()
    
    if new_version:
        DEVICE_CONFIG['version_check']['target_version'] = new_version
        print(f"✅ 目标版本已更新为: {new_version}")
    else:
        print("❌ 目标版本不能为空")

def update_operator():
    """更新比较操作符"""
    current = DEVICE_CONFIG['version_check']['operator']
    print(f"当前比较操作符: {current}")
    print("可用操作符:")
    print("  equals - 等于")
    print("  greater_than - 大于")
    print("  less_than - 小于")
    print("  contains - 包含")
    
    new_operator = input("输入新的操作符: ").strip()
    
    if new_operator in ['equals', 'greater_than', 'less_than', 'contains']:
        DEVICE_CONFIG['version_check']['operator'] = new_operator
        print(f"✅ 比较操作符已更新为: {new_operator}")
    else:
        print("❌ 无效的操作符")

def update_additional_checks():
    """更新额外检查条件"""
    print("额外检查条件管理")
    print("1. 添加检查条件")
    print("2. 删除检查条件")
    print("3. 启用/禁用额外检查")
    print("0. 返回")
    
    choice = input("请选择: ").strip()
    
    if choice == "1":
        add_check_condition()
    elif choice == "2":
        remove_check_condition()
    elif choice == "3":
        toggle_additional_checks()
    elif choice == "0":
        return
    else:
        print("❌ 无效选择")

def add_check_condition():
    """添加检查条件"""
    print("添加新的检查条件")
    field_path = input("字段路径 (如: sts.gpss): ").strip()
    operator = input("操作符 (equals/greater_than/less_than/contains): ").strip()
    value = input("比较值: ").strip()
    description = input("描述 (可选): ").strip()
    
    if field_path and operator and value:
        new_check = {
            "field_path": field_path,
            "operator": operator,
            "value": value,
            "description": description or f"{field_path} {operator} {value}"
        }
        
        DEVICE_CONFIG['additional_checks']['checks'].append(new_check)
        print(f"✅ 已添加检查条件: {new_check['description']}")
    else:
        print("❌ 字段路径、操作符和比较值不能为空")

def remove_check_condition():
    """删除检查条件"""
    checks = DEVICE_CONFIG['additional_checks']['checks']
    if not checks:
        print("❌ 没有检查条件可删除")
        return
    
    print("当前检查条件:")
    for i, check in enumerate(checks, 1):
        print(f"  {i}. {check['description']}")
    
    try:
        index = int(input("输入要删除的条件编号: ")) - 1
        if 0 <= index < len(checks):
            removed = checks.pop(index)
            print(f"✅ 已删除检查条件: {removed['description']}")
        else:
            print("❌ 无效的编号")
    except ValueError:
        print("❌ 请输入有效的数字")

def toggle_additional_checks():
    """切换额外检查的启用状态"""
    current = DEVICE_CONFIG['additional_checks']['enabled']
    new_status = not current
    DEVICE_CONFIG['additional_checks']['enabled'] = new_status
    print(f"✅ 额外检查已{'启用' if new_status else '禁用'}")

def update_topic_config():
    """更新Topic配置"""
    print("Topic配置更新")
    print("1. 数据Topic模式")
    print("2. 指令Topic模板")
    print("0. 返回")
    
    choice = input("请选择: ").strip()
    
    if choice == "1":
        current = DEVICE_CONFIG['data_topic_pattern']
        print(f"当前数据Topic模式: {current}")
        new_pattern = input("输入新的模式: ").strip()
        if new_pattern:
            DEVICE_CONFIG['data_topic_pattern'] = new_pattern
            print(f"✅ 数据Topic模式已更新为: {new_pattern}")
    elif choice == "2":
        current = DEVICE_CONFIG['command_topic_template']
        print(f"当前指令Topic模板: {current}")
        print("注意: 使用 {} 作为设备ID占位符")
        new_template = input("输入新的模板: ").strip()
        if new_template and "{}" in new_template:
            DEVICE_CONFIG['command_topic_template'] = new_template
            print(f"✅ 指令Topic模板已更新为: {new_template}")
        else:
            print("❌ 模板必须包含 {} 占位符")

def save_config():
    """保存配置到文件"""
    try:
        # 读取原配置文件
        with open('config.py', 'r', encoding='utf-8') as f:
            content = f.read()
        
        # 备份原文件
        backup_file = f"config.py.backup.{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        with open(backup_file, 'w', encoding='utf-8') as f:
            f.write(content)
        
        # 生成新的配置文件内容
        new_content = generate_config_file()
        
        # 写入新配置
        with open('config.py', 'w', encoding='utf-8') as f:
            f.write(new_content)
        
        print(f"✅ 配置已保存到 config.py")
        print(f"💾 原配置已备份到 {backup_file}")
        
    except Exception as e:
        print(f"❌ 保存配置失败: {e}")

def generate_config_file():
    """生成配置文件内容"""
    content = '''#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
MQTT设备控制器配置文件
"""

# MQTT服务器配置
MQTT_CONFIG = {
    "broker_host": "mqtt.omnivoltaic.com",
    "broker_port": 1883,         # MQTT代理服务器端口
    "username": "Admin",   # MQTT用户名（如果需要认证）
    "password": "7xzUV@MT",     # MQTT密码（如果需要认证）
    "keepalive": 60,             # 保持连接时间（秒）
    "qos": 1                     # 消息质量等级 (0, 1, 2)
}

# 设备配置
DEVICE_CONFIG = ''' + json.dumps(DEVICE_CONFIG, indent=4, ensure_ascii=False) + '''

# 日志配置
LOG_CONFIG = ''' + json.dumps(LOG_CONFIG, indent=4, ensure_ascii=False) + '''
'''
    return content

def main():
    """主函数"""
    if len(sys.argv) < 2:
        print("⚙️ 配置管理工具")
        print("=" * 50)
        print("用法:")
        print("  python config_manager.py show    - 显示当前配置")
        print("  python config_manager.py update  - 交互式更新配置")
        print("  python config_manager.py save    - 保存配置到文件")
        print("  python config_manager.py help    - 显示帮助信息")
        return
    
    command = sys.argv[1].lower()
    
    if command == "show":
        show_config()
    elif command == "update":
        update_config()
    elif command == "save":
        save_config()
    elif command == "help":
        print("⚙️ 配置管理工具帮助")
        print("=" * 50)
        print("功能说明:")
        print("  show   - 显示当前所有配置信息")
        print("  update - 交互式更新配置，支持修改各种参数")
        print("  save   - 将内存中的配置保存到 config.py 文件")
        print("  help   - 显示此帮助信息")
        print("\n注意事项:")
        print("  - 修改配置后需要重启程序才能生效")
        print("  - 保存前会自动创建备份文件")
        print("  - 配置修改会影响设备匹配和指令发送")
    else:
        print(f"❌ 未知命令: {command}")
        print("使用 'python config_manager.py help' 查看帮助信息")

if __name__ == "__main__":
    main()

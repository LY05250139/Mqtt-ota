#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
设备ID管理工具
"""

import json
import os
import sys
from datetime import datetime
from config import DEVICE_CONFIG

def get_device_statistics():
    """获取设备统计信息"""
    devices_file = "sent_devices.json"
    
    if not os.path.exists(devices_file):
        return None
    
    try:
        with open(devices_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        sent_devices = data.get('sent_devices', [])
        last_updated = data.get('last_updated', '未知')
        total_count = data.get('total_count', 0)
        sorted_by = data.get('sorted_by', '未知')
        description = data.get('description', '')
        
        # 计算设备范围
        device_range = "无设备记录"
        if sent_devices:
            try:
                prefixes = DEVICE_CONFIG["device_id_prefixes"]
                range_parts = []
                for prefix in prefixes:
                    suffixes = []
                    for device_id in sent_devices:
                        if device_id.startswith(prefix):
                            suffix = device_id[len(prefix):]
                            if suffix.isdigit():
                                suffixes.append(int(suffix))
                    if suffixes:
                        range_parts.append(f"{prefix}{min(suffixes):04d} - {prefix}{max(suffixes):04d}")
                if range_parts:
                    device_range = "; ".join(range_parts)
                else:
                    device_range = "无法解析设备范围"
            except:
                device_range = "解析失败"
        
        return {
            'sent_devices': sent_devices,
            'last_updated': last_updated,
            'total_count': total_count,
            'sorted_by': sorted_by,
            'description': description,
            'device_range': device_range,
            'first_device': sent_devices[0] if sent_devices else None,
            'last_device': sent_devices[-1] if sent_devices else None
        }
    except Exception as e:
        print(f"❌ 读取设备ID记录文件失败: {e}")
        return None

def view_sent_devices():
    """查看已发送指令的设备ID记录"""
    stats = get_device_statistics()
    
    if stats is None:
        print("❌ 设备ID记录文件不存在: sent_devices.json")
        print("   程序可能还没有运行过，或者没有成功发送过任何指令")
        return
    
    print("📋 已发送指令的设备ID记录")
    print("=" * 80)
    print(f"📁 记录文件: sent_devices.json")
    print(f"📅 最后更新: {stats['last_updated']}")
    print(f"📊 设备总数: {stats['total_count']}")
    print(f"🔄 排序方式: {stats['sorted_by']}")
    print(f"📝 说明: {stats['description']}")
    print(f"📈 设备范围: {stats['device_range']}")
    print("=" * 80)
    
    if stats['sent_devices']:
        print("📱 设备ID列表 (按批次和编号排序):")
        
        # 按批次分组显示
        prefixes = DEVICE_CONFIG["device_id_prefixes"]  # 从配置中获取
        batch_names = [f"第{i}批" for i in range(1, len(prefixes) + 1)]
        
        current_batch = -1
        batch_count = 0
        
        for i, device_id in enumerate(stats['sent_devices'], 1):
            # 确定设备批次
            device_batch = -1
            matched_prefix = ""
            for batch_index, prefix in enumerate(prefixes):
                if device_id.startswith(prefix):
                    device_batch = batch_index
                    matched_prefix = prefix
                    break
            
            # 如果是新批次，显示批次标题
            if device_batch != current_batch:
                current_batch = device_batch
                batch_count += 1
                if batch_count > 1:
                    print()  # 批次间空行
                
                if device_batch >= 0:
                    batch_name = batch_names[device_batch] if device_batch < len(batch_names) else f"第{device_batch+1}批"
                    print(f"  📦 {batch_name} ({matched_prefix}):")
                else:
                    print(f"  📦 其他批次 (未知前缀):")
            
            # 提取末尾编号用于显示
            if device_batch >= 0 and matched_prefix:
                suffix = device_id[len(matched_prefix):]
            else:
                suffix = "未知"
            print(f"    {i:3d}. {device_id} (编号: {suffix})")
        
        print("=" * 80)
        print(f"🔢 第一个设备: {stats['first_device']}")
        print(f"🔢 最后一个设备: {stats['last_device']}")
    else:
        print("📱 暂无设备记录")
    
    print("=" * 80)
    print(f"💡 提示: 这些设备已经收到过指令，不会重复发送")

def clear_sent_devices():
    """清除所有已发送指令的设备ID记录"""
    devices_file = "sent_devices.json"
    
    if not os.path.exists(devices_file):
        print("❌ 设备ID记录文件不存在，无需清除")
        return
    
    try:
        # 备份原文件
        backup_file = f"{devices_file}.backup.{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        with open(devices_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        with open(backup_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        
        # 创建空记录
        empty_data = {
            'sent_devices': [],
            'last_updated': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'total_count': 0,
            'sorted_by': 'device_id_suffix',
            'description': '按设备ID末尾编号排序的设备列表',
            'cleared_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'cleared_by': 'device_manager_tool'
        }
        
        with open(devices_file, 'w', encoding='utf-8') as f:
            json.dump(empty_data, f, ensure_ascii=False, indent=2)
        
        old_count = data.get('total_count', 0)
        print(f"✅ 已清除 {old_count} 个设备ID记录")
        print(f"💾 原记录已备份到: {backup_file}")
        print("🔄 程序重新启动后将重新判断并下发指令")
        
    except Exception as e:
        print(f"❌ 清除设备ID记录失败: {e}")

def show_statistics():
    """显示详细统计信息"""
    stats = get_device_statistics()
    
    if stats is None:
        print("❌ 无法获取设备统计信息")
        return
    
    print("📊 设备统计信息")
    print("=" * 60)
    print(f"📈 总设备数: {stats['total_count']}")
    print(f"📅 最后更新: {stats['last_updated']}")
    print(f"🔄 排序方式: {stats['sorted_by']}")
    print(f"📈 设备范围: {stats['device_range']}")
    
    if stats['sent_devices']:
        print(f"🔢 第一个设备: {stats['first_device']}")
        print(f"🔢 最后一个设备: {stats['last_device']}")
        
        # 按批次分析设备编号分布
        try:
            prefixes = DEVICE_CONFIG["device_id_prefixes"]
            batch_names = [f"第{i}批" for i in range(1, len(prefixes) + 1)]
            
            for batch_index, prefix in enumerate(prefixes):
                batch_devices = [d for d in stats['sent_devices'] if d.startswith(prefix)]
                if batch_devices:
                    batch_name = batch_names[batch_index] if batch_index < len(batch_names) else f"第{batch_index+1}批"
                    print(f"\n📦 {batch_name} ({prefix}) 统计:")
                    print(f"  设备数量: {len(batch_devices)} 个")
                    
                    # 提取编号
                    suffixes = []
                    for device_id in batch_devices:
                        suffix = device_id[len(prefix):]
                        if suffix.isdigit():
                            suffixes.append(int(suffix))
                    
                    if suffixes:
                        print(f"  编号范围: {min(suffixes):04d} - {max(suffixes):04d}")
                        print(f"  编号跨度: {max(suffixes) - min(suffixes) + 1}")
                        
                        # 检查是否有缺失的编号
                        full_range = set(range(min(suffixes), max(suffixes) + 1))
                        actual_suffixes = set(suffixes)
                        missing = full_range - actual_suffixes
                        
                        if missing:
                            missing_list = sorted(list(missing))
                            print(f"  ⚠️  缺失编号: {len(missing_list)} 个")
                            if len(missing_list) <= 5:
                                print(f"     缺失编号: {[f'{prefix}{s:04d}' for s in missing_list]}")
                            else:
                                print(f"     缺失编号: {[f'{prefix}{s:04d}' for s in missing_list[:5]]} ... (还有{len(missing_list)-5}个)")
                        else:
                            print("  ✅ 编号连续，无缺失")
                    else:
                        print("  ⚠️  无法解析编号")
                        
        except Exception as e:
            print(f"⚠️  分析编号分布时出错: {e}")
    
    print("=" * 60)

def main():
    """主函数"""
    if len(sys.argv) < 2:
        print("📋 设备ID管理工具")
        print("=" * 50)
        print("用法:")
        print("  python view_sent_devices.py view        - 查看设备ID记录")
        print("  python view_sent_devices.py clear       - 清除所有设备ID记录")
        print("  python view_sent_devices.py stats       - 显示统计信息")
        print("  python view_sent_devices.py help        - 显示帮助信息")
        return
    
    command = sys.argv[1].lower()
    
    if command == "view":
        view_sent_devices()
    elif command == "clear":
        print("⚠️  警告: 此操作将清除所有设备ID记录！")
        confirm = input("确认清除吗？(y/N): ").strip().lower()
        if confirm in ['y', 'yes']:
            clear_sent_devices()
        else:
            print("❌ 操作已取消")
    elif command == "stats":
        show_statistics()
    elif command == "export":
        export_batch_statistics()
    elif command == "help":
        print("📋 设备ID管理工具帮助")
        print("=" * 50)
        print("功能说明:")
        print("  view   - 查看已发送指令的设备ID列表，按末尾编号排序")
        print("  clear  - 清除所有设备ID记录，程序将重新判断并下发指令")
        print("  stats  - 显示详细的统计信息，包括编号分布分析")
        print("  export - 导出批次统计报告到文件")
        print("  help   - 显示此帮助信息")
        print("\n注意事项:")
        print("  - 清除操作会创建备份文件")
        print("  - 清除后程序需要重启才能重新下发指令")
        print("  - 设备ID按末尾编号排序，便于查看和管理")
    else:
        print(f"❌ 未知命令: {command}")
        print("使用 'python view_sent_devices.py help' 查看帮助信息")

def export_batch_statistics():
    """导出批次统计信息到文件"""
    stats = get_device_statistics()
    if not stats:
        print("❌ 无法获取设备统计信息")
        return
    
    # 生成文件名
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"batch_statistics_{timestamp}.txt"
    
    try:
        with open(filename, 'w', encoding='utf-8') as f:
            f.write("📊 批次统计报告\n")
            f.write("=" * 80 + "\n")
            f.write(f"📅 生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"📈 总设备数: {stats['total_count']}\n")
            f.write(f"📅 最后更新: {stats['last_updated']}\n")
            f.write(f"🔄 排序方式: {stats['sorted_by']}\n")
            f.write("=" * 80 + "\n\n")
            
            if stats['sent_devices']:
                # 按批次分组统计
                prefixes = DEVICE_CONFIG["device_id_prefixes"]
                batch_names = [f"第{i}批" for i in range(1, len(prefixes) + 1)]
                
                for batch_index, prefix in enumerate(prefixes):
                    batch_devices = [d for d in stats['sent_devices'] if d.startswith(prefix)]
                    if batch_devices:
                        batch_name = batch_names[batch_index] if batch_index < len(batch_names) else f"第{batch_index+1}批"
                        
                        # 提取编号并排序
                        numbers = []
                        for device_id in batch_devices:
                            suffix = device_id[len(prefix):]
                            if suffix.isdigit():
                                numbers.append(int(suffix))
                        
                        numbers.sort()
                        
                        f.write(f"📦 {batch_name} ({prefix}) 统计:\n")
                        f.write(f"  设备数量: {len(batch_devices)} 个\n")
                        if numbers:
                            f.write(f"  编号范围: {numbers[0]:04d} - {numbers[-1]:04d}\n")
                            f.write(f"  编号跨度: {numbers[-1] - numbers[0] + 1}\n")
                            
                            # 计算缺失编号
                            expected_numbers = set(range(numbers[0], numbers[-1] + 1))
                            actual_numbers = set(numbers)
                            missing_numbers = expected_numbers - actual_numbers
                            
                            if missing_numbers:
                                f.write(f"  ⚠️  缺失编号: {len(missing_numbers)} 个\n")
                                missing_list = sorted(list(missing_numbers))
                                f.write(f"     缺失编号: {missing_list[:10]}")
                                if len(missing_list) > 10:
                                    f.write(f" ... (还有{len(missing_list)-10}个)")
                                f.write("\n")
                            else:
                                f.write(f"  ✅ 编号完整: 无缺失\n")
                        f.write("\n")
                
                # 汇总信息
                f.write("📋 汇总信息:\n")
                f.write("-" * 40 + "\n")
                total_sent = stats['total_count']
                f.write(f"总下发数量: {total_sent}\n")
                for batch_index, prefix in enumerate(prefixes):
                    batch_name = batch_names[batch_index] if batch_index < len(batch_names) else f"第{batch_index+1}批"
                    f.write(f"{batch_name} ({prefix}): {len([d for d in stats['sent_devices'] if d.startswith(prefix)])} 个\n")
                
                # 其他批次
                other_devices = [d for d in stats['sent_devices'] 
                               if not any(d.startswith(p) for p in prefixes)]
                if other_devices:
                    f.write(f"其他批次: {len(other_devices)} 个\n")
                
                f.write("\n" + "=" * 80 + "\n")
                f.write("💡 说明: 此报告包含各批次的详细统计信息\n")
                f.write("📁 数据来源: sent_devices.json\n")
                f.write("🔄 排序方式: 按批次和设备ID末尾编号排序\n")
            else:
                f.write("❌ 暂无设备记录\n")
        
        print(f"✅ 批次统计报告已导出到: {filename}")
        print(f"📊 包含 {stats['total_count']} 个设备的统计信息")
        
    except Exception as e:
        print(f"❌ 导出失败: {e}")

if __name__ == "__main__":
    main()

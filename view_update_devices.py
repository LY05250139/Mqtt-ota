#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
查看已发送更新指令的设备工具
"""

import json
import time
from datetime import datetime
from config import DEVICE_CONFIG

def build_batch_data_from_sent_devices(sent_devices):
    """从扁平设备列表构建按批次分组的数据"""
    device_prefixes = DEVICE_CONFIG["device_id_prefixes"]
    sorted_devices = sorted(sent_devices)
    batches = []

    for index, prefix in enumerate(device_prefixes, start=1):
        devices = [device_id for device_id in sorted_devices if device_id.startswith(prefix)]
        batches.append({
            'batch_name': f'第{index}批',
            'prefix': prefix,
            'updated_count': len(devices),
            'device_ids': devices
        })

    return batches

def normalize_update_record(data):
    """兼容新旧格式，统一生成按批次分组的数据结构"""
    batches = data.get('batches')
    if isinstance(batches, list):
        normalized_batches = []
        flat_devices = []

        for index, prefix in enumerate(DEVICE_CONFIG["device_id_prefixes"], start=1):
            batch = next((item for item in batches if item.get('prefix') == prefix), None)
            devices = batch.get('device_ids', []) if batch else []
            normalized_batches.append({
                'batch_name': batch.get('batch_name', f'第{index}批') if batch else f'第{index}批',
                'prefix': prefix,
                'updated_count': len(devices),
                'device_ids': devices
            })
            flat_devices.extend(devices)

        return normalized_batches, flat_devices

    sent_devices = data.get('sent_devices', [])
    return build_batch_data_from_sent_devices(sent_devices), sent_devices

def get_update_device_statistics():
    """获取更新设备统计信息"""
    try:
        # 读取更新设备记录文件
        update_devices_file = DEVICE_CONFIG["update_device_management"]["record_file"]
        
        with open(update_devices_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        return data
    except FileNotFoundError:
        print(f"❌ 更新设备记录文件不存在: {update_devices_file}")
        return None
    except Exception as e:
        print(f"❌ 读取更新设备记录文件失败: {e}")
        return None

def view_update_devices():
    """查看已发送更新指令的设备"""
    print("🔍 查看已发送更新指令的设备")
    print("=" * 60)
    
    # 获取统计信息
    data = get_update_device_statistics()
    if not data:
        return
    
    batches, sent_devices = normalize_update_record(data)
    total_count = data.get('total_count', len(sent_devices))
    last_updated = data.get('last_updated', '未知')
    
    print(f"📊 统计概览:")
    print(f"   总设备数: {total_count}")
    print(f"   最后更新: {last_updated}")
    print()
    
    if sent_devices:
        print("📋 已发送更新指令的设备列表:")
        print("-" * 60)
        
        for batch in batches:
            devices = batch['device_ids']
            print(f"📦 {batch['batch_name']} {batch['prefix']} ({batch['updated_count']} 个设备):")
            
            if devices:
                # 每行显示10个设备ID
                for i in range(0, len(devices), 10):
                    batch_ids = devices[i:i+10]
                    print("   " + ", ".join(batch_ids))
            else:
                print("   暂无已更新设备")
            print()
        
        print("💡 提示: 这些设备已经收到过更新指令，不会重复发送")
    else:
        print("📭 暂无已发送更新指令的设备")

def clear_update_devices():
    """清除所有已发送更新指令的设备记录"""
    print("🗑️ 清除更新设备记录")
    print("=" * 60)
    
    try:
        update_devices_file = DEVICE_CONFIG["update_device_management"]["record_file"]
        
        # 创建空的记录文件
        batches = build_batch_data_from_sent_devices([])
        data = {
            'batches': batches,
            'sent_devices': [],
            'last_updated': time.strftime('%Y-%m-%d %H:%M:%S'),
            'total_count': 0,
            'sorted_by': 'batch_and_suffix',
            'description': '按十个批次分组展示的更新设备列表'
        }
        
        with open(update_devices_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        
        print("✅ 已清除所有更新设备记录")
        print(f"📁 文件: {update_devices_file}")
        
    except Exception as e:
        print(f"❌ 清除更新设备记录失败: {e}")

def show_update_statistics():
    """显示更新设备统计信息"""
    print("📊 更新设备统计信息")
    print("=" * 60)
    
    # 获取统计信息
    data = get_update_device_statistics()
    if not data:
        return
    
    batches, sent_devices = normalize_update_record(data)
    total_count = data.get('total_count', len(sent_devices))
    last_updated = data.get('last_updated', '未知')
    
    print(f"📅 生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"📈 总设备数: {total_count}")
    print(f"📅 最后更新: {last_updated}")
    print(f"🔄 排序方式: batch_and_suffix")
    print("=" * 60)
    print()
    
    for batch in batches:
        prefix = batch['prefix']
        devices = batch['device_ids']
        print(f"📦 {batch['batch_name']} {prefix} 批次统计:")
        print(f"  设备数量: {batch['updated_count']} 个")
        
        if devices:
            numbers = []
            for device_id in devices:
                suffix = device_id[len(prefix):]
                if suffix.isdigit():
                    numbers.append(int(suffix))
            
            if numbers:
                numbers.sort()
                min_num = min(numbers)
                max_num = max(numbers)
                print(f"  编号范围: {min_num:04d} - {max_num:04d}")
                print(f"  编号跨度: {max_num - min_num + 1}")
                
                missing_numbers = []
                for i in range(min_num, max_num + 1):
                    if i not in numbers:
                        missing_numbers.append(i)
                
                if missing_numbers:
                    print(f"  ⚠️  缺失编号: {len(missing_numbers)} 个")
                    if len(missing_numbers) <= 20:
                        formatted_missing = [f"{x:04d}" for x in missing_numbers]
                        print(f"     缺失编号: {formatted_missing}")
                    else:
                        formatted_missing = [f"{x:04d}" for x in missing_numbers[:10]]
                        print(f"     缺失编号: {formatted_missing} ... (还有{len(missing_numbers)-10}个)")
                else:
                    print("  ✅ 无缺失编号")
        print()
    
    print("📋 汇总信息:")
    print("-" * 40)
    print(f"总下发数量: {total_count}")
    for batch in batches:
        print(f"{batch['batch_name']} {batch['prefix']}: {batch['updated_count']} 个")
    
    print()
    print("=" * 60)
    print("💡 说明: 此报告包含各批次的详细统计信息")
    print(f"📁 数据来源: {DEVICE_CONFIG['update_device_management']['record_file']}")
    print("🔄 排序方式: 按批次和设备ID末尾编号排序")

def export_update_batch_statistics():
    """导出更新批次统计报告"""
    print("📤 导出更新批次统计报告")
    print("=" * 60)
    
    try:
        # 获取统计信息
        data = get_update_device_statistics()
        if not data:
            return
        
        batches, sent_devices = normalize_update_record(data)
        total_count = data.get('total_count', len(sent_devices))
        last_updated = data.get('last_updated', '未知')
        
        # 生成报告文件名
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        report_file = f"update_batch_statistics_{timestamp}.txt"
        
        # 生成报告内容
        report_content = f"""📊 更新批次统计报告
================================================================================
📅 生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
📈 总设备数: {total_count}
📅 最后更新: {last_updated}
🔄 排序方式: batch_and_suffix
================================================================================

"""
        
        for batch in batches:
            prefix = batch['prefix']
            devices = batch['device_ids']
            report_content += f"""📦 {batch['batch_name']} {prefix} 批次统计:
  设备数量: {batch['updated_count']} 个
"""
            
            if devices:
                numbers = []
                for device_id in devices:
                    suffix = device_id[len(prefix):]
                    if suffix.isdigit():
                        numbers.append(int(suffix))
                
                if numbers:
                    numbers.sort()
                    min_num = min(numbers)
                    max_num = max(numbers)
                    report_content += f"""  编号范围: {min_num:04d} - {max_num:04d}
  编号跨度: {max_num - min_num + 1}
"""
                    
                    missing_numbers = []
                    for i in range(min_num, max_num + 1):
                        if i not in numbers:
                            missing_numbers.append(i)
                    
                    if missing_numbers:
                        report_content += f"""  ⚠️  缺失编号: {len(missing_numbers)} 个
     缺失编号: {missing_numbers[:10]}{'...' if len(missing_numbers) > 10 else ''}
"""
                    else:
                        report_content += "  ✅ 无缺失编号\n"
            report_content += "\n"
        
        report_content += f"""📋 汇总信息:
----------------------------------------
总下发数量: {total_count}
"""
        for batch in batches:
            report_content += f"{batch['batch_name']} {batch['prefix']}: {batch['updated_count']} 个\n"
        
        report_content += f"""
================================================================================
💡 说明: 此报告包含各批次的详细统计信息
📁 数据来源: {DEVICE_CONFIG['update_device_management']['record_file']}
🔄 排序方式: 按批次和设备ID末尾编号排序
"""
        
        # 写入报告文件
        with open(report_file, 'w', encoding='utf-8') as f:
            f.write(report_content)
        
        print(f"✅ 更新批次统计报告已导出")
        print(f"📁 文件: {report_file}")
        
    except Exception as e:
        print(f"❌ 导出更新批次统计报告失败: {e}")

def main():
    """主函数"""
    while True:
        print("\n🔧 更新设备管理工具")
        print("=" * 40)
        print("1. 查看已发送更新指令的设备")
        print("2. 显示更新设备统计信息")
        print("3. 导出更新批次统计报告")
        print("4. 清除更新设备记录")
        print("0. 退出")
        print("-" * 40)
        
        choice = input("请选择操作 (0-4): ").strip()
        
        if choice == '1':
            view_update_devices()
        elif choice == '2':
            show_update_statistics()
        elif choice == '3':
            export_update_batch_statistics()
        elif choice == '4':
            confirm = input("⚠️  确定要清除所有更新设备记录吗？(y/N): ").strip().lower()
            if confirm == 'y':
                clear_update_devices()
            else:
                print("❌ 操作已取消")
        elif choice == '0':
            print("👋 再见！")
            break
        else:
            print("❌ 无效选择，请重新输入")

if __name__ == "__main__":
    main()

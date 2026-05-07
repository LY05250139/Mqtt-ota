#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
日志管理工具
"""

import os
import glob
import json
from datetime import datetime, timedelta
from config import LOG_CONFIG

def get_log_files():
    """获取所有日志文件信息"""
    # 查找所有日志文件，包括主文件和备份文件
    log_patterns = [
        LOG_CONFIG['file'],  # 主日志文件
        f"{LOG_CONFIG['file']}.*"  # 备份文件
    ]
    
    log_files = []
    for pattern in log_patterns:
        log_files.extend(glob.glob(pattern))
    
    # 去重
    log_files = list(set(log_files))
    
    files_info = []
    for log_file in log_files:
        try:
            stat = os.stat(log_file)
            files_info.append({
                'name': log_file,
                'size': stat.st_size,
                'modified': datetime.fromtimestamp(stat.st_mtime),
                'size_mb': round(stat.st_size / (1024 * 1024), 2)
            })
        except Exception as e:
            print(f"❌ 获取文件信息失败 {log_file}: {e}")
    
    # 按修改时间排序
    files_info.sort(key=lambda x: x['modified'], reverse=True)
    return files_info

def show_log_status():
    """显示日志状态"""
    print("📋 日志文件状态")
    print("=" * 80)
    
    files_info = get_log_files()
    
    if not files_info:
        print("❌ 没有找到日志文件")
        return
    
    total_size = 0
    for file_info in files_info:
        total_size += file_info['size']
        status = "🟢 当前" if file_info['name'] == LOG_CONFIG['file'] else "📄 备份"
        print(f"{status} {file_info['name']:<30} {file_info['size_mb']:>8}MB {file_info['modified'].strftime('%Y-%m-%d %H:%M:%S')}")
    
    print("=" * 80)
    print(f"📊 总文件数: {len(files_info)}")
    print(f"📊 总大小: {round(total_size / (1024 * 1024), 2)}MB")
    print(f"⚙️  最大文件大小: {LOG_CONFIG.get('max_size', 10 * 1024 * 1024) // (1024 * 1024)}MB")
    print(f"⚙️  保留文件数: {LOG_CONFIG.get('backup_count', 5)}")
    print(f"⚙️  清理天数: {LOG_CONFIG.get('cleanup_days', 30)}天")

def cleanup_logs(days=None):
    """清理旧日志文件"""
    if days is None:
        days = LOG_CONFIG.get("cleanup_days", 30)
    
    print(f"🧹 清理 {days} 天前的日志文件")
    print("=" * 50)
    
    cutoff_date = datetime.now() - timedelta(days=days)
    files_info = get_log_files()
    
    cleaned_count = 0
    cleaned_size = 0
    
    for file_info in files_info:
        # 跳过当前日志文件
        if file_info['name'] == LOG_CONFIG['file']:
            continue
            
        if file_info['modified'] < cutoff_date:
            try:
                os.remove(file_info['name'])
                cleaned_count += 1
                cleaned_size += file_info['size']
                print(f"✅ 已删除: {file_info['name']} ({file_info['size_mb']}MB)")
            except Exception as e:
                print(f"❌ 删除失败: {file_info['name']} - {e}")
    
    if cleaned_count > 0:
        print("=" * 50)
        print(f"🎉 清理完成！删除了 {cleaned_count} 个文件，释放了 {round(cleaned_size / (1024 * 1024), 2)}MB 空间")
    else:
        print("ℹ️  没有需要清理的旧日志文件")

def archive_logs():
    """归档当前日志文件"""
    current_log = LOG_CONFIG['file']
    if not os.path.exists(current_log):
        print("❌ 当前日志文件不存在")
        return
    
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    archive_name = f"{current_log}.{timestamp}"
    
    try:
        os.rename(current_log, archive_name)
        print(f"✅ 日志已归档为: {archive_name}")
        print("💡 程序重启后将创建新的日志文件")
    except Exception as e:
        print(f"❌ 归档失败: {e}")

def show_log_tail(lines=50):
    """显示日志文件末尾内容"""
    current_log = LOG_CONFIG['file']
    if not os.path.exists(current_log):
        print("❌ 当前日志文件不存在")
        return
    
    try:
        with open(current_log, 'r', encoding='utf-8') as f:
            all_lines = f.readlines()
            tail_lines = all_lines[-lines:] if len(all_lines) > lines else all_lines
            
        print(f"📄 日志文件末尾 {len(tail_lines)} 行")
        print("=" * 80)
        for line in tail_lines:
            print(line.rstrip())
    except Exception as e:
        print(f"❌ 读取日志文件失败: {e}")

def main():
    """主函数"""
    import sys
    
    if len(sys.argv) < 2:
        print("📋 日志管理工具")
        print("=" * 50)
        print("用法:")
        print("  python log_manager.py status     - 显示日志状态")
        print("  python log_manager.py cleanup    - 清理旧日志文件")
        print("  python log_manager.py cleanup 7  - 清理7天前的日志文件")
        print("  python log_manager.py archive    - 归档当前日志文件")
        print("  python log_manager.py tail       - 显示日志末尾50行")
        print("  python log_manager.py tail 100   - 显示日志末尾100行")
        return
    
    command = sys.argv[1].lower()
    
    if command == "status":
        show_log_status()
    elif command == "cleanup":
        days = int(sys.argv[2]) if len(sys.argv) > 2 else None
        cleanup_logs(days)
    elif command == "archive":
        archive_logs()
    elif command == "tail":
        lines = int(sys.argv[2]) if len(sys.argv) > 2 else 50
        show_log_tail(lines)
    else:
        print(f"❌ 未知命令: {command}")

if __name__ == "__main__":
    main()

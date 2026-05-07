# 📋 日志管理说明

## 🎯 概述

本系统提供了完善的日志管理功能，包括日志轮转、自动清理、状态监控等特性，确保日志文件不会无限增长，同时保留重要的历史记录。

## ⚙️ 配置参数

在 `config.py` 中的 `LOG_CONFIG` 配置：

```python
LOG_CONFIG = {
    "level": "INFO",                    # 日志级别: DEBUG, INFO, WARNING, ERROR
    "file": "mqtt_controller.log",      # 主日志文件名
    "format": "%(asctime)s - %(levelname)s - %(message)s",  # 日志格式
    "max_size": 10 * 1024 * 1024,      # 单个日志文件最大大小 (10MB)
    "backup_count": 5,                  # 保留的备份文件数量
    "enable_rotation": True,            # 是否启用日志轮转
    "cleanup_days": 30,                 # 清理多少天前的日志文件
}
```

## 🔄 日志轮转机制

### 自动轮转
- 当主日志文件达到 `max_size` 大小时，自动创建备份文件
- 备份文件命名格式：`mqtt_controller.log.1`, `mqtt_controller.log.2`, 等等
- 最多保留 `backup_count` 个备份文件
- 超过数量的最旧文件会被自动删除

### 轮转示例
```
mqtt_controller.log      (当前日志文件)
mqtt_controller.log.1    (第1个备份)
mqtt_controller.log.2    (第2个备份)
mqtt_controller.log.3    (第3个备份)
mqtt_controller.log.4    (第4个备份)
mqtt_controller.log.5    (第5个备份)
```

## 🧹 自动清理

### 清理策略
- 程序启动时自动清理超过 `cleanup_days` 天的旧日志文件
- 只清理备份文件，不清理当前正在使用的日志文件
- 清理操作会记录到日志中

### 清理条件
- 文件修改时间超过指定天数
- 文件不是当前正在使用的主日志文件

## 🛠️ 日志管理工具

使用 `log_manager.py` 工具进行日志管理：

### 基本用法
```bash
python log_manager.py [命令] [参数]
```

### 可用命令

#### 1. 查看日志状态
```bash
python log_manager.py status
```
- 显示所有日志文件信息
- 显示文件大小、修改时间
- 显示配置参数

#### 2. 清理旧日志
```bash
python log_manager.py cleanup          # 清理30天前的日志
python log_manager.py cleanup 7        # 清理7天前的日志
```

#### 3. 归档当前日志
```bash
python log_manager.py archive
```
- 将当前日志文件重命名为带时间戳的备份文件
- 程序重启后将创建新的日志文件

#### 4. 查看日志内容
```bash
python log_manager.py tail             # 显示末尾50行
python log_manager.py tail 100         # 显示末尾100行
```

## 📊 日志文件结构

### 主日志文件
- **文件名**: `mqtt_controller.log`
- **编码**: UTF-8
- **格式**: `时间戳 - 级别 - 消息内容`

### 备份文件
- **命名**: `mqtt_controller.log.1`, `mqtt_controller.log.2`, ...
- **编码**: UTF-8
- **格式**: 与主文件相同

## 📈 监控和统计

### 日志状态信息
- 总文件数量
- 总占用空间
- 文件修改时间
- 配置参数

### 自动统计
- 程序启动时显示已加载的设备ID数量
- 程序停止时显示本次运行统计
- 日志清理时显示清理结果

## 🔧 维护建议

### 定期维护
1. **每周检查**: 使用 `python log_manager.py status` 检查日志状态
2. **定期清理**: 根据磁盘空间情况调整 `cleanup_days` 参数
3. **监控大小**: 根据日志量调整 `max_size` 和 `backup_count` 参数

### 故障排除
1. **日志文件被占用**: 确保程序已停止后再进行归档操作
2. **磁盘空间不足**: 减少 `backup_count` 或增加 `cleanup_days`
3. **日志丢失**: 检查 `enable_rotation` 是否启用

## 📝 最佳实践

### 配置建议
- **生产环境**: `max_size=50MB`, `backup_count=10`, `cleanup_days=30`
- **测试环境**: `max_size=10MB`, `backup_count=3`, `cleanup_days=7`
- **开发环境**: `max_size=5MB`, `backup_count=2`, `cleanup_days=3`

### 监控建议
- 设置磁盘空间监控
- 定期检查日志文件数量
- 监控日志轮转频率

## 🚨 注意事项

1. **文件锁定**: 程序运行时无法归档主日志文件
2. **编码问题**: 确保所有日志文件使用UTF-8编码
3. **权限问题**: 确保程序有读写日志文件的权限
4. **备份重要**: 重要日志建议定期备份到其他位置

## 📞 技术支持

如遇到日志管理问题，请检查：
1. 配置文件是否正确
2. 磁盘空间是否充足
3. 文件权限是否正确
4. 程序是否正常运行

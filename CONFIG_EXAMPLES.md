# ⚙️ 配置修改示例

## 🎯 概述

本系统提供了灵活的配置管理，支持通过修改 `config.py` 文件或使用 `config_manager.py` 工具来调整各种参数。

## 📋 常用配置修改

### 1. 修改目标设备编号前缀

**场景**: 设备ID从 `TXEX251014` 改为 `TXEX251015`

**方法1 - 直接修改配置文件**:
```python
# 在 config.py 中修改
DEVICE_CONFIG = {
    "device_id_prefix": "TXEX251015",  # 修改这里
    "device_id_pattern": r"^TXEX251015\d{5,6}$",  # 同时修改正则表达式
    # ... 其他配置
}
```

**方法2 - 使用配置管理工具**:
```bash
python config_manager.py update
# 选择 1. 设备ID前缀
# 输入新的前缀: TXEX251015
```

### 2. 修改发送的指令内容

**场景**: 指令从 `5555` 改为 `8888`

**方法1 - 直接修改配置文件**:
```python
DEVICE_CONFIG = {
    "command_message": "8888",  # 修改这里
    # ... 其他配置
}
```

**方法2 - 使用配置管理工具**:
```bash
python config_manager.py update
# 选择 2. 指令内容
# 输入新的指令内容: 8888
```

### 3. 修改判断字段

**场景**: 从检查 `att.frmv` 改为检查 `sts.version`

**方法1 - 直接修改配置文件**:
```python
DEVICE_CONFIG = {
    "version_check": {
        "field_path": "sts.version",  # 修改这里
        "target_version": "2.2.2",
        "operator": "equals",
    },
    # ... 其他配置
}
```

**方法2 - 使用配置管理工具**:
```bash
python config_manager.py update
# 选择 3. 版本检查字段
# 输入新的字段路径: sts.version
```

### 4. 修改目标版本号

**场景**: 目标版本从 `2.2.2` 改为 `3.0.0`

**方法1 - 直接修改配置文件**:
```python
DEVICE_CONFIG = {
    "version_check": {
        "field_path": "att.frmv",
        "target_version": "3.0.0",  # 修改这里
        "operator": "equals",
    },
    # ... 其他配置
}
```

**方法2 - 使用配置管理工具**:
```bash
python config_manager.py update
# 选择 4. 目标版本号
# 输入新的目标版本: 3.0.0
```

### 5. 修改比较操作符

**场景**: 从 `equals` 改为 `greater_than`（版本大于指定值）

**方法1 - 直接修改配置文件**:
```python
DEVICE_CONFIG = {
    "version_check": {
        "field_path": "att.frmv",
        "target_version": "2.0.0",
        "operator": "greater_than",  # 修改这里
    },
    # ... 其他配置
}
```

**方法2 - 使用配置管理工具**:
```bash
python config_manager.py update
# 选择 5. 比较操作符
# 输入新的操作符: greater_than
```

## 🔧 高级配置

### 1. 添加额外检查条件

**场景**: 除了版本检查，还要检查GPS信号强度

**直接修改配置文件**:
```python
DEVICE_CONFIG = {
    "additional_checks": {
        "enabled": True,  # 启用额外检查
        "checks": [
            {
                "field_path": "sts.gpss",
                "operator": "greater_than",
                "value": 3,
                "description": "GPS信号强度大于3"
            },
            {
                "field_path": "dta.batp",
                "operator": "greater_than",
                "value": 20,
                "description": "电池电量大于20%"
            }
        ]
    },
    # ... 其他配置
}
```

**使用配置管理工具**:
```bash
python config_manager.py update
# 选择 6. 添加额外检查条件
# 选择 1. 添加检查条件
# 输入字段路径: sts.gpss
# 输入操作符: greater_than
# 输入比较值: 3
# 输入描述: GPS信号强度大于3
```

### 2. 修改Topic配置

**场景**: 修改数据Topic模式或指令Topic模板

**直接修改配置文件**:
```python
DEVICE_CONFIG = {
    "data_topic_pattern": "dt/V02/GPRSV3//CG/+",  # 修改数据Topic
    "command_topic_template": "cmd/V02/GPRSV3//CG/{}",  # 修改指令Topic
    # ... 其他配置
}
```

**使用配置管理工具**:
```bash
python config_manager.py update
# 选择 7. 修改Topic配置
# 选择 1. 数据Topic模式 或 2. 指令Topic模板
```

### 3. 修改设备管理配置

**场景**: 禁用防重复发送，允许重复发送指令

**直接修改配置文件**:
```python
DEVICE_CONFIG = {
    "device_management": {
        "prevent_duplicate": False,  # 禁用防重复发送
        "record_file": "sent_devices.json",
        "auto_save": True,
        "sort_by_suffix": True,
    },
    # ... 其他配置
}
```

## 📊 配置验证

### 检查当前配置
```bash
python config_manager.py show
```

### 验证配置正确性
修改配置后，建议：
1. 使用 `python config_manager.py show` 查看配置
2. 重启程序测试配置是否生效
3. 查看日志确认配置正确

## 🔄 配置热重载

目前配置修改后需要重启程序才能生效。未来版本将支持热重载功能。

## 📝 配置备份

使用配置管理工具修改配置时，会自动创建备份文件：
- 备份文件格式: `config.py.backup.YYYYMMDD_HHMMSS`
- 建议定期清理旧的备份文件

## ⚠️ 注意事项

### 1. 配置一致性
- 修改设备ID前缀时，同时修改正则表达式
- 修改Topic模板时，确保包含 `{}` 占位符
- 修改字段路径时，确保JSON中存在该字段

### 2. 测试建议
- 修改配置后先在测试环境验证
- 重要配置修改前先备份
- 监控日志确认配置生效

### 3. 常见问题
- **设备匹配失败**: 检查设备ID前缀和正则表达式
- **指令发送失败**: 检查Topic模板格式
- **条件判断错误**: 检查字段路径和操作符

## 🚀 最佳实践

### 1. 配置管理
- 使用版本控制管理配置文件
- 重要修改前创建备份
- 记录配置修改原因和时间

### 2. 测试流程
1. 修改配置
2. 保存配置
3. 重启程序
4. 查看日志
5. 验证功能

### 3. 监控建议
- 监控配置修改后的设备匹配情况
- 监控指令发送成功率
- 定期检查配置是否合理

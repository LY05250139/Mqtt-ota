# MQTT设备控制器

这是一个用于订阅设备数据并自动下发指令的MQTT脚本。

## 功能说明

- 订阅格式为 `dt/V01/GPRSV2//CG/设备id` 的topic（设备ID为B072452409开头的14位）
- 当收到任何设备数据时，自动向对应设备下发固定指令 `"1111"`
- 指令发送到格式为 `cmd/V01/GPRSV2//CG/设备id` 的topic

## 文件说明

- `mqtt_device_controller.py` - 主脚本文件
- `config.py` - 配置文件
- `requirements.txt` - Python依赖包
- `README.md` - 说明文档

## 安装依赖

```bash
pip install -r requirements.txt
```

## 配置说明

编辑 `config.py` 文件来配置MQTT服务器和设备参数：

```python
# MQTT服务器配置
MQTT_CONFIG = {
    "broker_host": "localhost",  # MQTT代理服务器地址
    "broker_port": 1883,         # MQTT代理服务器端口
    "username": None,            # MQTT用户名（如果需要认证）
    "password": None,            # MQTT密码（如果需要认证）
    "keepalive": 60,             # 保持连接时间（秒）
    "qos": 1                     # 消息质量等级 (0, 1, 2)
}

# 设备配置
DEVICE_CONFIG = {
    "data_topic_pattern": "dt/V01/GPRSV2//CG/+",  # 设备数据topic模式
    "command_topic_template": "cmd/V01/GPRSV2//CG/{}",  # 指令topic模板
    "command_message": "1111",  # 固定指令内容
}
```

## 使用方法

1. 修改 `config.py` 中的MQTT服务器配置
2. 运行脚本：

```bash
python mqtt_device_controller.py
```

## 日志

脚本会生成日志文件 `mqtt_controller.log`，记录所有操作和错误信息。

## 工作原理

1. 脚本连接到指定的MQTT代理服务器
2. 订阅所有匹配 `dt/V01/GPRSV2//CG/+` 模式的topic
3. 当收到任何设备数据时：
   - 解析出B072452409开头的14位设备ID
   - 向 `cmd/V01/GPRSV2//CG/设备ID` topic发送固定指令 `"1111"`
4. 记录所有操作到日志文件

## 注意事项

- 确保MQTT代理服务器正在运行并可访问
- 如果MQTT服务器需要认证，请在配置文件中设置用户名和密码
- 脚本会持续运行直到手动停止（Ctrl+C）

# Mac 快速启动
在解压后的项目目录打开终端，执行：

```
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python main.py
```
默认实时硬件模式，端口 /dev/cu.usbserial-2130，1500000 baud。关闭其他占用串口的程序。点击 Start Live Recording，再进入 Dish 01。停止后原始串口字节保存于 ~/MideaMonitorData/raw，图表每约100ms取均值，历史数据库与 Demo 分开。S1–S8 对应 CH0–CH7，空间图不代表实际位置。未校准 ADC counts，不是 N 或 Pa。协议由实测文件反推，CRC、丢包和实际硬件运行未验证。若没有数据，需 Nathan 的启动命令/固件协议。Demo 模式：`MIDEA_HARDWARE=0 python main.py`。换端口：`MIDEA_PORT=/dev/cu.usbserial-XXXX python main.py`。

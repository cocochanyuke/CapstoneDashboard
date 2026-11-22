# Hardware interface — intentionally NOT claimed as integrated

The team's DR3 slides describe 8 ADC inputs on an ADS8688, an STM32F103 controller, and USB serial output. Bench measurements have used only one physical RP-C18.3-ST sensor. The slides report 8k samples/s per input, and the bench preview reports missing samples on AIN0.

Before enabling Hardware Mode, obtain the **actual current firmware protocol** (packet/header/endian/time stamps/sample indices), measured baudrate/throughput, real test data, channel-to-sensor patch mapping, and voltage-to-force calibration for each sealed patch. Implement the serial reader and chunked disk logger off the UI thread, with packet loss and duration validation. The `data.series.SensorSeries` used by the app today is a *demo* on-screen buffer and must not be used as the only storage for 4-hour 8k/s data.

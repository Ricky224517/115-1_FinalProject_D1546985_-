import network, time, json, dht, machine, ubinascii
from machine import Pin, PWM
from umqtt.simple import MQTTClient

import esp32.wifi_config as cfg  # Wi-Fi / MQTT 帳密放在 wifi_config.py（不上傳 GitHub）


# ---- Settings ----
STUDENT_ID = cfg.STUDENT_ID
TOPIC = (STUDENT_ID + "/aita/esp32/dht22").encode()

DHT_PIN = 4
BUZZER_PIN = 25
LED_R_PIN = 23         # 紅
LED_G_PIN = 22         # 綠
HUMI_LIMIT = 40        # 濕度超過這個值就響
BEEP_FREQ = 200        # 蜂鳴器頻率 (Hz)
BEEP_DUTY = 300        # 音量 (0~1023)，約 30%
BEEP_TIME = 0.5        # 響一次的秒數
INTERVAL = 2           # 每幾秒量一次

# Client ID 候選清單：broker 拒絕 (MQTTException 2) 時會依序換下一個試
CLIENT_ID_LIST = [
    STUDENT_ID.encode(),
    (STUDENT_ID + "-esp32").encode(),
    b"esp32-" + ubinascii.hexlify(machine.unique_id()),
]

sensor11 = dht.DHT11(Pin(DHT_PIN))
buzzer = PWM(Pin(BUZZER_PIN))
buzzer.duty(0)         # 開機先靜音
led_r = Pin(LED_R_PIN, Pin.OUT)
led_g = Pin(LED_G_PIN, Pin.OUT)
led_r.value(0)
led_g.value(0)


def wifi_connect():
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    if not wlan.isconnected():
        wlan.disconnect()
        time.sleep(1)
        wlan.connect(cfg.WIFI_SSID, cfg.WIFI_PASS)
        for _ in range(30):
            if wlan.isconnected():
                break
            time.sleep(1)
        print("Wi-Fi status after connect:", wlan.status())
    if not wlan.isconnected():
        raise RuntimeError("Wi-Fi connect failed")
    print("Wi-Fi IP:", wlan.ifconfig()[0])
    return wlan


def mqtt_connect():
    last_err = None
    for cid in CLIENT_ID_LIST:
        try:
            c = MQTTClient(cid, cfg.MQTT_BROKER, port=cfg.MQTT_PORT,
                           user=cfg.MQTT_USER, password=cfg.MQTT_PASS,
                           keepalive=60, ssl=True)
            c.connect()
            print("MQTT connected, client id:", cid)
            return c
        except Exception as e:
            print("MQTT connect failed with", cid, "->", e)
            last_err = e
            time.sleep(1)
    raise last_err


def show_led(is_high):
    if is_high:        # 濕度高：紅燈
        led_g.value(0)
        led_r.value(1)
    else:              # 濕度正常：綠燈
        led_r.value(0)
        led_g.value(1)


def beep_once():
    buzzer.freq(BEEP_FREQ)
    buzzer.duty(BEEP_DUTY)
    time.sleep(BEEP_TIME)
    buzzer.duty(0)     # 靜音


wlan = wifi_connect()
print("Wi-Fi test:", wlan.isconnected(), wlan.ifconfig())

client = mqtt_connect()
print("Publish topic:", TOPIC)

# DHT11 溫溼度感測器 + MQTT 上傳 + LED + 蜂鳴器
try:
    while True:
        # 1. 讀感測器
        try:
            sensor11.measure()
            temp11 = sensor11.temperature()
            humi11 = sensor11.humidity()
            print("temperature(DHT11):", temp11, "Humidity(DHT11):", humi11)
        except OSError as e:
            print("DHT read failed:", e)
            time.sleep(INTERVAL)
            continue

        # 2. 上傳到 MQTT (Node-RED 從這個 topic 收資料)
        try:
            payload = json.dumps({"temperature": temp11, "humidity": humi11})
            client.publish(TOPIC, payload)
            print("MQTT published:", payload)
        except Exception as e:
            print("MQTT publish failed:", e, "-> reconnecting")
            try:
                client = mqtt_connect()
            except Exception as e2:
                print("MQTT reconnect failed:", e2)

        # 3. LED + 蜂鳴器
        if humi11 > HUMI_LIMIT:
            print("Humidity > %d, red LED + beep!" % HUMI_LIMIT)
            show_led(True)
            beep_once()
        else:
            show_led(False)

        time.sleep(INTERVAL)
finally:
    # 不管是按停止(Ctrl+C)或出錯，都會執行這裡，確保燈和蜂鳴器關閉
    try:
        client.disconnect()
    except Exception:
        pass
    buzzer.duty(0)
    buzzer.deinit()
    led_r.value(0)
    led_g.value(0)
    print("DHT demo done!")
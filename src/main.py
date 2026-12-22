import json
import math
import uuid
from datetime import datetime
from getpass import getpass
from pathlib import Path

import paho.mqtt.client as mqtt


MQTT_BROKER = "mqtt.clearsky.idv.tw"
MQTT_PORT = 8883
MQTT_USER = "aita"
TOPIC = "D1546985/aita/esp32/dht22"
DATA_FILE = Path(__file__).resolve().parent / "data" / "readings.jsonl"


def on_connect(client, userdata, flags, reason_code, properties):
    """連線成功後訂閱 ESP32 資料。"""
    if reason_code.is_failure:
        print("MQTT 連線失敗：", reason_code, flush=True)
        return
    print("MQTT 已連線", flush=True)
    client.subscribe(TOPIC, qos=1)


def on_subscribe(client, userdata, mid, reason_codes, properties):
    """顯示訂閱結果。"""
    if any(code.is_failure for code in reason_codes):
        print("訂閱失敗：", reason_codes, flush=True)
    else:
        print("訂閱成功，等待 ESP32 資料……", flush=True)


def on_message(client, userdata, msg):
    """顯示收到的溫濕度並儲存到檔案。"""
    try:
        data = json.loads(msg.payload.decode("utf-8"))
        temperature = data["temperature"]
        humidity = data["humidity"]
        if type(temperature) not in (int, float) or not math.isfinite(temperature):
            raise ValueError("溫度格式錯誤")
        if type(humidity) not in (int, float) or not 0 <= humidity <= 100:
            raise ValueError("濕度格式錯誤")
        now = datetime.now().astimezone().isoformat(timespec="seconds")
        record = {"time": now, "temperature": temperature, "humidity": humidity}
        print(f"時間：{now}  溫度：{temperature:.1f} °C  濕度：{humidity:.1f}%", flush=True)
        print("燈號：", "紅燈" if humidity >= 60 else "綠燈", flush=True)
        DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
        with open(DATA_FILE, "a", encoding="utf-8") as file:
            file.write(json.dumps(record, ensure_ascii=False) + "\n")
    except (ValueError, KeyError, TypeError, OSError) as exc:
        print("資料處理失敗：", exc, flush=True)


def main():
    print("ESP32 即時溫濕度接收程式", flush=True)
    password = getpass("請輸入 MQTT 密碼：")
    client = mqtt.Client(
        mqtt.CallbackAPIVersion.VERSION2,
        client_id="pc-" + uuid.uuid4().hex[:12],
    )
    client.username_pw_set(MQTT_USER, password)
    client.tls_set()
    client.on_connect = on_connect
    client.on_subscribe = on_subscribe
    client.on_message = on_message
    client.reconnect_delay_set(min_delay=1, max_delay=30)
    client.connect_async(MQTT_BROKER, MQTT_PORT, keepalive=60)
    print("正在連接 MQTT……按 Ctrl + C 結束", flush=True)
    try:
        client.loop_forever(retry_first_connection=True)
    except KeyboardInterrupt:
        print("\n程式已停止")
    finally:
        client.disconnect()


if __name__ == "__main__":
    main()

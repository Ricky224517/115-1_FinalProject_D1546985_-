# MQTT Topic 規劃表

## 1. 專題名稱

ESP32 宿舍防潮感測器

## 2. MQTT 連線資訊

- Broker：mqtt.clearsky.idv.tw
- Port：8883

## 3. Topic 規劃

| Topic | 發布端 | 訂閱端 | 用途 |
| --- | --- | --- | --- |
| D1546985/aita/esp32/dht22 | ESP32 | Node-RED、電腦 Python | 傳送溫濕度資料 |
| D1546985/aita/esp32/dht22/request | MQTT Explorer 或 Node-RED | ESP32 | 傳送狀態查詢訊息 |  #其他程式讀取狀態

## 4. 溫濕度資料格式

ESP32 使用 JSON 格式傳送資料。

{
  "temperature": 21,
  "humidity": 46
}

## 5. 資料欄位說明

| 欄位 | 說明 | 單位 |
| --- | --- | --- |
| temperature | 溫度 | °C |
| humidity | 濕度 | % |

## 6. QoS 設定

- ESP32 發布溫濕度資料使用 QoS 0。
- 電腦 Python 程式使用 QoS 1 訂閱。
- ESP32 使用 QoS 1 訂閱查詢主題。

QoS 0 為最多傳送一次。
QoS 1 為至少傳送一次，可能收到重複訊息。

## 7. 燈號與蜂鳴器規則

| 濕度範圍 | LED | 蜂鳴器 |
| --- | --- | --- |
| 低於 60% | 綠燈 | 關閉 |
| 60% 至 75% | 紅燈 | 關閉 |
| 高於 75% | 紅燈 | 短響 |

## 8. 系統資料流程

ESP32 讀取 DHT 感測器資料。

ESP32 將溫濕度資料發布至 MQTT Broker。

Node-RED 訂閱資料並更新儀表與圖表。

電腦 Python 程式訂閱資料並儲存至 readings.jsonl。

## 9. 資料更新間隔

ESP32 約每 2 秒量測並發布一次溫濕度資料。
[English](README.md) · **繁體中文**

# 羅勒種植箱：ESP8266 上的潮汐式灌溉

我在室內種羅勒，完全沒有日光。土壤探頭說乾了，一顆小泵浦就從底部把花盆外槽灌滿，然後關掉，水靠重力沿同一根管子流回去。迴圈跑在 ESP8266 上，資料回報給 Home Assistant。澆水其實不難，難的是讓晶片別在第二支程式跟它講話時重開機。

<img src="docs/img/rig-hero.jpg" width="520" alt="種植箱全景：四盞環形燈用伸縮桿圍著一盆徒長的羅勒，盆緣包著鋁箔，花盆放在當外槽用的白色塑膠桶裡。左側柱子上掛著 ESP8266 板、小 OLED 和藍色繼電器模組。層架下方是一個黑色乳清蛋白桶當水箱，蓋子上裝著電路。">

*2026-09-20 攝。層架下的黑桶是水箱。鋁箔是擋蕈蚋用的。OLED 上的 `TANK -0.0%` 是真的 bug：感測器掛了，螢幕印的是 `-nan%`，見[已知問題](docs/known-issues.zh-TW.md)。*

## 一顆泵浦、一根管子

![剖面圖：下方水箱裝著泵浦，蓋子上有 HC-SR04，一根管子通到上方外槽。泵浦開就淹灌，泵浦關水就虹吸回流。](docs/img/hydraulics.png)

控制看的是土壤濕度，因為水量量得太粗：淹一次，探頭讀值只動大約 5% 的量程；一次水量才 2 cm 左右，超音波約 0.3 cm 的解析度相對太粗。所以做法是灌固定水量、等、讀值，不夠再來一次。

```mermaid
flowchart TD
  C{"每 10 分鐘，08:00-24:00：土壤低於 30%、水夠、無故障、鎖定期過了？"} -- 是 --> F["淹灌：到水量、6 cm 下限或 120 秒就停"]
  F --> D["排水：泵浦關，等 3 分鐘"]
  D --> S["靜置 10 分鐘再讀土壤"]
  S --> T{"土壤達 45%，或已跑 5 輪？"}
  T -- 否 --> F
  T -- 是 --> E["確認水有流回來"]
```

- 水量設 1.8 cm，實際抽走約 1.9 cm（約 247 ml），花約 34 秒，其中約 6 秒是把空虹吸管裡的空氣排掉。
- 20 秒後水位沒動，代表泵浦沒引到水。停 3 秒再試，最多三次。
- 門檻（`Water below` 30%、`Stop at` 45%、`Lockout`）都是 Home Assistant 上的 number，不用重燒就能改。`Lockout` 在 yaml 裡是 12 小時，我的裝置上是 5 小時。

## 別人一打招呼就重開機的盒子

ESP8266 一直重開機，常常一小時好幾次集中發生，兩波之間又能安穩地跑 86 到 113 分鐘。API 握手全部失敗的同時，ping 一直是 1 到 2 ms。負載下量電源也正常（3V3 上有 3.29 V），看不出明顯的欠壓。

最後抓到的觸發條件是第二個客戶端：

```mermaid
sequenceDiagram
  participant HA as Home Assistant
  participant B as basil（ESP8266）
  participant S as 第二個客戶端
  HA->>B: API 連線中
  S->>B: Noise 握手
  B--xB: Exception 重開
  B--xHA: 連線中斷
```

原本 23 小時、878 行日誌都沒有任何例外重開，我接上第二個客戶端，三分鐘內重開三次。拿掉 `captive_portal:` 之後多出 2008 B 靜態 RAM（48900 → 46892 B）和 40922 B flash，只接 Home Assistant 連跑了 12.8 小時。

規則是任何時候只能有一個 API 客戶端，而且光停掉另一個還不夠，要等裝置自己的 keepalive 逾時。**觸發條件確定了，機制還沒查出來。** 哪些假設已經排除、哪個跟記憶體有關的說法查證後撤回，都寫在[穩定性分析](docs/stability.zh-TW.md)。

## 泵浦的保護

- 6 cm 下限，每 2 秒檢查，因為潛水泵浦乾轉幾秒就燒。
- 獨立的 130 秒看門狗。
- 排水故障鎖定：等完排水時間後，一次水量有超過 60% 沒回來，就停掉自動澆水。
- 水箱見底警報、最多 5 輪，探頭離開土壤時讀值會變成 unknown。
- 管路本身：水箱在外槽下面，斷電就等於排乾。

萬一繼電器接點燒黏，唯一擋得住淹水的是外槽通回水箱的溢流孔，**到現在還沒做**。細節在[澆水與保護機制](docs/watering.zh-TW.md)。

## 蕈蚋、鋁箔、石頭

蕈蚋住進來了。我把澆水門檻調低，讓幼蟲沒有濕的表土可待，再用戳了針孔的鋁箔蓋住土面（孔徑 1 mm 以下，土還能呼吸）。到十一月蕈蚋沒了，換成一層石頭當屏障，門檻也調回去。

<img src="docs/img/rig-earlier.jpg" width="360" alt="包鋁箔之前的同一套裝置：茂盛的羅勒幼苗長在裸露的深色土裡，土壤探頭的接頭夾在盆緣。">

*還沒包鋁箔的時候，幼苗比首圖裡的矮，也比較茂盛。*

## 燈

四盞環燈合計 6.2 W，大約是盒子上寫的 60 W 的十分之一。照目前 15.5 小時（09:00 到 00:30，2026-12-24 起）算，約 10.4 mol/m²/day，低於羅勒要的 12 到 16，而且這還是偏樂觀的算法。燈要貼到冠層上方約 10 cm，首圖那些徒長的莖就是沒做到的下場。[排程寫在韌體裡，改了兩版都不行](docs/grow-light.zh-TW.md)，現在排程交給 Home Assistant。

## 硬體

| 零件 | 型號 | 備註 |
|---|---|---|
| MCU | NodeMCU v3（Lolin），ESP8266EX | 第一次走 USB（CH340），之後 OTA |
| 土壤濕度 | HW-390 電容式 v2.0 | 接 **3V3**，不可接 5V |
| 水箱液位 | HC-SR04 | 5V，ECHO 加 1k/2k 分壓 |
| 箱內環境 | DHT11 | 量箱內空氣 |
| 顯示 | SSD1306 0.96" OLED，I2C 0x3C | 直立安裝 |
| 繼電器 | SRD-05VDC-SL-C 4 路，用 2 路 | 拔掉 JD-VCC 跳線帽 |
| 泵浦 | 潛水式 2.5-6V，約 3W | M7 二極體吸收反電動勢 |
| 轉換器 | 2× LM2596S + RY8326 5V/3A | 共用一顆 12V 電源 |
| 水箱 | ON Gold Standard 900g 乳清蛋白桶 | 實測約 130 cm²，1 cm ≈ 130 ml |
| 外槽 | PP 容器，約 500 ml | 放盆後可用約 200 ml |

接腳、會燒零件的接錯方式、電源與 OLED 見[硬體筆記](docs/hardware.zh-TW.md)。每一條線在 [`docs/WIRING.txt`](docs/WIRING.txt)（中英雙語 ASCII 圖；裡面還是寫幾何算出的 ~143 cm²，韌體用實測的 130）。

Home Assistant 拿到各項感測器、一個補光燈開關、五個可調數值和四個按鈕。泵浦刻意不開放出去。[實體與警報清單](docs/home-assistant.zh-TW.md)。

## 建置

```sh
cp secrets.yaml.example secrets.yaml
openssl rand -base64 32    # 貼到 basil_api_key；範例裡的佔位字串會被拒絕
# 另外填 wifi_ssid、wifi_password、fallback_password

esphome run basil.yaml --device COM15        # 第一次燒錄，走 USB
esphome run basil.yaml --device basil.local  # 之後走 OTA
```

`--device` 一定要帶，不然 ESPHome 會停下來問你。`basil.yaml` 裡的時區和 SNTP 伺服器要改成你自己的。OTA 刻意不設密碼：以我家的區網來說，密碼弄丟的風險比有人偷推韌體還高。

OTA 和三支 Python 小工具（`trigger-water.py`、`watch-water.py`、`set-numbers.py`）也都是 API 客戶端。先擋住 Home Assistant，等裝置放掉連線，否則它會重開。照這樣等約 80 秒再加 2 分鐘，一次上傳 18.34 秒就過。能等久一點更好：有一次等了三分鐘還是重開（[步驟](docs/ota.zh-TW.md)）。

`basil-bench.yaml` 是舊的校正用版本（感測器、按住才動的泵浦按鈕、本機網頁），不要燒到完成品上。

## 還沒解決

- 第二次握手為什麼會當：程式錯誤，還是記憶體配置失敗。
- `pump_min_cm` 仍是猜的（6）。
- 溢流孔。

2026 年 9 月做好，repo 裡最新的量測是 2026-11-20。故障紀錄（包括一次停擺三小時，原因只是一個鬆掉的接頭）見[已知問題](docs/known-issues.zh-TW.md)。MIT 授權，見 [LICENSE](LICENSE)。

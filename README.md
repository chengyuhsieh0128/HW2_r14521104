# 遙測作業二 - 避難所空氣品質分析

## 專案結構

```
遙測作業二/
├── data/                           # 資料目錄
│   ├── 避難收容處所點位檔案v9.csv   # 原始避難所資料
│   ├── shelter_data_cleaned.csv    # 清理後資料
│   ├── spatial_audit_report.json   # 空間審計報告
│   └── semantic_analysis_report.json # 語意分析報告
├── scripts/                        # 程式碼目錄
│   └── shelter_aqi_analysis.py     # 主要分析程式
├── requirements.txt                # Python 套件需求
└── README.md                       # 專案說明
```

## 第一階段：專案初始化與資料審計

### 功能描述
1. **資料載入** - 讀取避難所 CSV 資料，處理編碼問題
2. **空間審計** - 檢查座標系統混淆、偵測離群值
3. **語意分析** - 分析設施名稱，新增 is_indoor 欄位
4. **報告生成** - 產生詳細的審計報告

### 執行方式

```bash
# 安裝依賴套件
pip install -r requirements.txt

# 執行分析
python scripts/shelter_aqi_analysis.py
```

### 輸出檔案
- `shelter_data_cleaned.csv` - 清理後的避難所資料（包含 is_indoor 欄位）
- `spatial_audit_report.json` - 空間審計詳細報告
- `semantic_analysis_report.json` - 語意分析詳細報告
- `full_analysis_report.json` - 完整分析報告

### 主要類別：ShelterAQIAnalysis

#### 核心方法
- `load_shelter_data()` - 載入避難所資料
- `spatial_audit()` - 執行空間審計
- `coordinate_system_check()` - 檢查 EPSG:3826 vs EPSG:4326
- `outlier_detection()` - 檢測空間離群值
- `semantic_analysis()` - 語意分析設施名稱
- `add_is_indoor_column()` - 新增室內/室外分類欄位
- `generate_report()` - 產生完整報告

## 技術特點

### 空間審計
- 自動檢測座標系統（WGS84 vs TWD97）
- 使用 IQR 統計方法偵測離群值
- 資料完整性檢查與品質評分

### 語意分析
- 關鍵字匹配分類設施類型
- 支援室內/室外/未知三種分類
- 與原有資料欄位交叉驗證

### 資料處理
- 多編碼支援（UTF-8, Big5, GBK）
- 自動型別轉換與缺失值處理
- 結構化報告輸出

## 後續開發

### 第二階段預期功能
- 空氣品質資料整合
- 空間內插分析
- 避難所適宜性評估

### 第三階段預期功能
- 視覺化介面
- 即時監控系統
- 預警機制整合

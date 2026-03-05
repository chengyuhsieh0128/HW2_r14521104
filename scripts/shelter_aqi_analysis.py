#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
避難所空氣品質分析 - 第一階段：專案初始化與資料審計

作者: [Your Name]
日期: 2026-03-04
描述: 
- 讀取避難所 CSV 資料
- 進行空間審計（檢查 EPSG:3826 與 EPSG:4326 混淆、離群值）
- 利用語意分析設施名稱來新增 is_indoor 欄位
"""

import pandas as pd
import numpy as np
import json
import re
import math
import requests
from typing import Dict, List, Tuple, Optional
import logging
from pathlib import Path
import warnings

# 設定日誌
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# 視覺化套件
try:
    import folium
    from folium import plugins
    FOLIUM_AVAILABLE = True
except ImportError:
    FOLIUM_AVAILABLE = False

# 座標轉換套件
try:
    from pyproj import Transformer
    PYPROJ_AVAILABLE = True
except ImportError:
    PYPROJ_AVAILABLE = False

# 抑制警告
warnings.filterwarnings('ignore')


class DistanceCalculator:
    """距離計算類別"""
    
    @staticmethod
    def haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        """
        使用 Haversine 公式計算兩點間距離
        
        Args:
            lat1, lon1: 第一點座標（緯度, 經度）
            lat2, lon2: 第二點座標（緯度, 經度）
            
        Returns:
            距離（公里）
        """
        # 地球半徑（公里）
        R = 6371.0
        
        # 轉為弧度
        lat1_rad = math.radians(lat1)
        lon1_rad = math.radians(lon1)
        lat2_rad = math.radians(lat2)
        lon2_rad = math.radians(lon2)
        
        # Haversine 公式
        dlat = lat2_rad - lat1_rad
        dlon = lon2_rad - lon1_rad
        
        a = (math.sin(dlat/2)**2 + 
             math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(dlon/2)**2)
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))
        
        distance = R * c
        return distance


class CoordinateTransformer:
    """座標轉換器"""
    
    def __init__(self):
        if not PYPROJ_AVAILABLE:
            raise ImportError("PyProj 未安裝，無法進行座標轉換")
        
        self.twd97_to_wgs84 = Transformer.from_crs("EPSG:3826", "EPSG:4326", always_xy=True)
        self.wgs84_to_twd97 = Transformer.from_crs("EPSG:4326", "EPSG:3826", always_xy=True)
    
    def transform_twd97_to_wgs84(self, x: float, y: float) -> Tuple[float, float]:
        """TWD97 轉 WGS84"""
        lon, lat = self.twd97_to_wgs84.transform(x, y)
        return lon, lat
    
    def transform_wgs84_to_twd97(self, lon: float, lat: float) -> Tuple[float, float]:
        """WGS84 轉 TWD97"""
        x, y = self.wgs84_to_twd97.transform(lon, lat)
        return x, y
    
    def auto_transform_coordinates(self, df: pd.DataFrame, lon_col: str, lat_col: str) -> pd.DataFrame:
        """
        自動檢測座標系統並轉換為 WGS84
        
        Args:
            df: 包含座標的 DataFrame
            lon_col: 經度欄位名稱
            lat_col: 緯度欄位名稱
            
        Returns:
            轉換後的 DataFrame
        """
        df_copy = df.copy()
        
        # 檢測座標系統
        sample_lon = df_copy[lon_col].dropna().iloc[0] if not df_copy[lon_col].dropna().empty else 0
        sample_lat = df_copy[lat_col].dropna().iloc[0] if not df_copy[lat_col].dropna().empty else 0
        
        # 台灣座標範圍檢查
        if (150000 <= sample_lon <= 350000) and (2400000 <= sample_lat <= 2800000):
            # TWD97 坐標，需要轉換
            logger.info("檢測到 TWD97 坐標，轉換為 WGS84")
            
            for idx, row in df_copy.iterrows():
                if pd.notna(row[lon_col]) and pd.notna(row[lat_col]):
                    lon, lat = self.transform_twd97_to_wgs84(row[lon_col], row[lat_col])
                    df_copy.at[idx, lon_col] = lon
                    df_copy.at[idx, lat_col] = lat
        else:
            logger.info("檢測到 WGS84 坐標，無需轉換")
        
        return df_copy


class AQIDataManager:
    """AQI 資料管理器"""
    
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key
        self.api_base_url = "https://data.epa.gov.tw/api/v2/aqx_p_432"
        self.aqi_data = None
        self.simulation_mode = False
        self.simulation_threshold = 50
        self.simulation_value = 150
    
    def fetch_aqi_data(self, use_api: bool = True) -> pd.DataFrame:
        """
        獲取 AQI 資料
        
        Args:
            use_api: 是否使用 API，False 則使用模擬資料
            
        Returns:
            AQI 資料 DataFrame
        """
        if use_api and self.api_key:
            return self._fetch_from_api()
        else:
            return self._generate_mock_data()
    
    def _fetch_from_api(self) -> pd.DataFrame:
        """從環保署 API 獲取資料"""
        try:
            params = {
                'api_key': self.api_key,
                'limit': 100
            }
            
            response = requests.get(self.api_base_url, params=params, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            
            # 轉換為 DataFrame
            records = data.get('records', [])
            if not records:
                raise ValueError("API 回應中沒有資料")
            
            df = pd.DataFrame(records)
            
            # 清理和標準化欄位
            if 'AQI' in df.columns:
                df['AQI'] = pd.to_numeric(df['AQI'], errors='coerce')
            
            if 'Longitude' in df.columns and 'Latitude' in df.columns:
                df['Longitude'] = pd.to_numeric(df['Longitude'], errors='coerce')
                df['Latitude'] = pd.to_numeric(df['Latitude'], errors='coerce')
            
            self.aqi_data = df
            logger.info(f"成功獲取 {len(df)} 筆 AQI 資料")
            return df
            
        except Exception as e:
            logger.error(f"API 獲取失敗: {e}")
            return self._generate_mock_data()
    
    def _generate_mock_data(self) -> pd.DataFrame:
        """生成模擬 AQI 資料"""
        logger.info("使用模擬 AQI 資料")
        
        # 台灣主要城市 AQI 測站模擬資料
        mock_data = [
            {'SiteName': '基隆', 'County': '基隆市', 'AQI': 45, 'Longitude': 121.7, 'Latitude': 25.1},
            {'SiteName': '台北', 'County': '台北市', 'AQI': 55, 'Longitude': 121.5, 'Latitude': 25.0},
            {'SiteName': '新北', 'County': '新北市', 'AQI': 62, 'Longitude': 121.4, 'Latitude': 25.0},
            {'SiteName': '桃園', 'County': '桃園市', 'AQI': 48, 'Longitude': 121.3, 'Latitude': 24.9},
            {'SiteName': '新竹', 'County': '新竹市', 'AQI': 38, 'Longitude': 120.9, 'Latitude': 24.8},
            {'SiteName': '台中', 'County': '台中市', 'AQI': 72, 'Longitude': 120.6, 'Latitude': 24.1},
            {'SiteName': '彰化', 'County': '彰化縣', 'AQI': 68, 'Longitude': 120.5, 'Latitude': 24.0},
            {'SiteName': '雲林', 'County': '雲林縣', 'AQI': 85, 'Longitude': 120.4, 'Latitude': 23.7},
            {'SiteName': '嘉義', 'County': '嘉義市', 'AQI': 58, 'Longitude': 120.4, 'Latitude': 23.5},
            {'SiteName': '台南', 'County': '台南市', 'AQI': 65, 'Longitude': 120.2, 'Latitude': 23.0},
            {'SiteName': '高雄', 'County': '高雄市', 'AQI': 78, 'Longitude': 120.3, 'Latitude': 22.6},
            {'SiteName': '屏東', 'County': '屏東縣', 'AQI': 52, 'Longitude': 120.5, 'Latitude': 22.5},
            {'SiteName': '宜蘭', 'County': '宜蘭縣', 'AQI': 42, 'Longitude': 121.7, 'Latitude': 24.7},
            {'SiteName': '花蓮', 'County': '花蓮縣', 'AQI': 35, 'Longitude': 121.6, 'Latitude': 23.9},
            {'SiteName': '台東', 'County': '台東縣', 'AQI': 40, 'Longitude': 121.1, 'Latitude': 22.8}
        ]
        
        self.aqi_data = pd.DataFrame(mock_data)
        return self.aqi_data
    
    def enable_simulation_mode(self, threshold: int = 50, simulated_value: int = 150):
        """
        啟用情境模擬模式
        
        Args:
            threshold: AQI 閾值
            simulated_value: 模擬的 AQI 值
        """
        self.simulation_mode = True
        self.simulation_threshold = threshold
        self.simulation_value = simulated_value
        logger.info(f"啟用模擬模式：AQI < {threshold} 時設為 {simulated_value}")
    
    def get_aqi_value(self, site_name: str) -> int:
        """
        獲取測站 AQI 值（支援模擬模式）
        
        Args:
            site_name: 測站名稱
            
        Returns:
            AQI 值
        """
        if self.aqi_data is None:
            return 50
        
        station_data = self.aqi_data[self.aqi_data['SiteName'] == site_name]
        if station_data.empty:
            return 50
        
        aqi = station_data['AQI'].iloc[0]
        
        # 模擬模式邏輯
        if self.simulation_mode and aqi < self.simulation_threshold:
            return self.simulation_value
        
        return aqi


class NearestStationMatcher:
    """最近測站匹配器"""
    
    def __init__(self, shelter_df: pd.DataFrame, aqi_df: pd.DataFrame):
        self.shelter_df = shelter_df
        self.aqi_df = aqi_df
        self.distance_calc = DistanceCalculator()
    
    def find_nearest_station(self, shelter_lat: float, shelter_lon: float) -> Tuple[dict, float]:
        """
        找出距離避難所最近的 AQI 測站
        
        Args:
            shelter_lat, shelter_lon: 避難所座標
            
        Returns:
            (最近測站資訊, 距離)
        """
        min_distance = float('inf')
        nearest_station = None
        
        for _, station in self.aqi_df.iterrows():
            if pd.isna(station['Latitude']) or pd.isna(station['Longitude']):
                continue
                
            distance = self.distance_calc.haversine_distance(
                shelter_lat, shelter_lon, 
                station['Latitude'], station['Longitude']
            )
            
            if distance < min_distance:
                min_distance = distance
                nearest_station = station.to_dict()
        
        return nearest_station, min_distance
    
    def calculate_all_distances(self) -> pd.DataFrame:
        """
        計算所有避難所到最近測站的距離
        
        Returns:
            包含距離資訊的 DataFrame
        """
        results = []
        
        for _, shelter in self.shelter_df.iterrows():
            if pd.isna(shelter['緯度']) or pd.isna(shelter['經度']):
                continue
            
            nearest_station, distance = self.find_nearest_station(
                shelter['緯度'], shelter['經度']
            )
            
            result = {
                'shelter_name': shelter['避難收容處所名稱'],
                'shelter_lat': shelter['緯度'],
                'shelter_lon': shelter['經度'],
                'is_indoor': shelter.get('is_indoor', 'unknown'),
                'nearest_station': nearest_station.get('SiteName') if nearest_station else None,
                'station_aqi': nearest_station.get('AQI') if nearest_station else None,
                'distance_to_station': distance,
                'station_lat': nearest_station.get('Latitude') if nearest_station else None,
                'station_lon': nearest_station.get('Longitude') if nearest_station else None
            }
            
            results.append(result)
        
        return pd.DataFrame(results)


class RiskClassifier:
    """風險分類器"""
    
    @staticmethod
    def classify_risk(aqi_value: int, is_indoor: str) -> Tuple[str, str]:
        """
        根據 AQI 值和避難所類型分類風險
        
        Args:
            aqi_value: AQI 數值
            is_indoor: 避難所類型 ('indoor', 'outdoor', 'unknown')
            
        Returns:
            (風險等級, 風險描述)
        """
        if pd.isna(aqi_value):
            return 'Unknown', 'AQI 資料缺失'
        
        # High Risk: AQI > 100
        if aqi_value > 100:
            return 'High Risk', f'AQI {aqi_value} - 對所有族群不健康'
        
        # Warning: AQI > 50 且為室外
        elif aqi_value > 50 and is_indoor == 'outdoor':
            return 'Warning', f'AQI {aqi_value} - 室外活動敏感族群應注意'
        
        # Low Risk: 其他情況
        elif aqi_value <= 50:
            return 'Low Risk', f'AQI {aqi_value} - 空氣品質良好'
        
        # Moderate: AQI 51-100 且為室內
        else:
            return 'Moderate', f'AQI {aqi_value} - 室內空氣品質可接受'
    
    @staticmethod
    def get_risk_color(risk_level: str) -> str:
        """
        取得風險等級對應顏色
        
        Args:
            risk_level: 風險等級
            
        Returns:
            顏色代碼
        """
        color_map = {
            'High Risk': '#FF0000',    # 紅色
            'Warning': '#FFA500',      # 橙色
            'Moderate': '#FFFF00',     # 黃色
            'Low Risk': '#00FF00',     # 綠色
            'Unknown': '#808080'       # 灰色
        }
        return color_map.get(risk_level, '#808080')


class RiskAssessmentExporter:
    """風險評估輸出器"""
    
    @staticmethod
    def create_risk_labeled_dataframe(distance_df: pd.DataFrame) -> pd.DataFrame:
        """
        建立包含風險標籤的 DataFrame
        
        Args:
            distance_df: 距離計算結果 DataFrame
            
        Returns:
            包含風險標籤的 DataFrame
        """
        classifier = RiskClassifier()
        
        # 新增風險分類欄位
        distance_df[['risk_level', 'risk_description']] = distance_df.apply(
            lambda row: classifier.classify_risk(
                row['station_aqi'], 
                row['is_indoor']
            ), 
            axis=1, 
            result_type='expand'
        )
        
        # 新增風險顏色欄位
        distance_df['risk_color'] = distance_df['risk_level'].apply(
            classifier.get_risk_color
        )
        
        # 重新排列欄位順序
        column_order = [
            'shelter_name', 'is_indoor', 'nearest_station', 'station_aqi',
            'distance_to_station', 'risk_level', 'risk_description', 'risk_color',
            'shelter_lat', 'shelter_lon', 'station_lat', 'station_lon'
        ]
        
        return distance_df[column_order]
    
    @staticmethod
    def export_to_csv(df: pd.DataFrame, output_dir: Path, filename: str = "shelter_risk_assessment.csv"):
        """
        匯出風險評估結果為 CSV
        
        Args:
            df: 風險評估 DataFrame
            output_dir: 輸出目錄
            filename: 輸出檔案名稱
        """
        output_path = output_dir / filename
        df.to_csv(output_path, index=False, encoding='utf-8-sig')
        logger.info(f"風險評估結果已匯出至 {output_path}")


class AQIShelterMap:
    """AQI 避難所地圖視覺化類別"""
    
    def __init__(self, shelter_df: pd.DataFrame, aqi_df: pd.DataFrame):
        if not FOLIUM_AVAILABLE:
            raise ImportError("Folium 未安裝，無法建立地圖")
        
        self.shelter_df = shelter_df
        self.aqi_df = aqi_df
        self.map = None
        self.coord_transformer = CoordinateTransformer() if PYPROJ_AVAILABLE else None
        
    def create_base_map(self, center_lat: float = 23.8, center_lon: float = 120.9, zoom: int = 8) -> folium.Map:
        """
        建立基礎地圖
        
        Args:
            center_lat, center_lon: 地圖中心點
            zoom: 縮放等級
            
        Returns:
            Folium 地圖物件
        """
        self.map = folium.Map(
            location=[center_lat, center_lon],
            zoom_start=zoom,
            tiles='OpenStreetMap'
        )
        
        # 新增圖層控制
        folium.LayerControl().add_to(self.map)
        
        return self.map
    
    def add_aqi_layer(self, name: str = "AQI 測站"):
        """
        新增 AQI 測站圖層
        
        Args:
            name: 圖層名稱
        """
        if self.map is None:
            raise ValueError("請先建立基礎地圖")
        
        aqi_layer = folium.FeatureGroup(name=name)
        
        for _, station in self.aqi_df.iterrows():
            if pd.isna(station['Latitude']) or pd.isna(station['Longitude']) or pd.isna(station['AQI']):
                continue
            
            # AQI 顏色對應
            aqi = station['AQI']
            if aqi <= 50:
                color = 'green'
            elif aqi <= 100:
                color = 'yellow'
            elif aqi <= 150:
                color = 'orange'
            else:
                color = 'red'
            
            # 建立測站標記
            popup_text = f"""
            <b>{station['SiteName']}</b><br>
            縣市: {station.get('County', '未知')}<br>
            AQI: {aqi}<br>
            狀態: {self._get_aqi_status(aqi)}
            """
            
            folium.CircleMarker(
                location=[station['Latitude'], station['Longitude']],
                radius=8,
                popup=popup_text,
                color='black',
                weight=1,
                fillColor=color,
                fillOpacity=0.8
            ).add_to(aqi_layer)
        
        aqi_layer.add_to(self.map)
    
    def add_shelter_layer(self, name: str = "避難所"):
        """
        新增避難所圖層
        
        Args:
            name: 圖層名稱
        """
        if self.map is None:
            raise ValueError("請先建立基礎地圖")
        
        shelter_layer = folium.FeatureGroup(name=name)
        
        for _, shelter in self.shelter_df.iterrows():
            if pd.isna(shelter['緯度']) or pd.isna(shelter['經度']):
                continue
            
            # 根據室內/室外類型選擇圖標
            is_indoor = shelter.get('is_indoor', 'unknown')
            if is_indoor == 'indoor':
                icon_color = 'blue'
                icon_symbol = 'building'
            elif is_indoor == 'outdoor':
                icon_color = 'green'
                icon_symbol = 'tree'
            else:
                icon_color = 'gray'
                icon_symbol = 'question-mark'
            
            popup_text = f"""
            <b>{shelter['避難收容處所名稱']}</b><br>
            類型: {is_indoor}<br>
            地址: {shelter.get('避難收容處所地址', '未知')}<br>
            預計收容人數: {shelter.get('預計收容人數', '未知')}
            """
            
            folium.Marker(
                location=[shelter['緯度'], shelter['經度']],
                popup=popup_text,
                icon=folium.Icon(color=icon_color, icon=icon_symbol, prefix='fa')
            ).add_to(shelter_layer)
        
        shelter_layer.add_to(self.map)
    
    def _get_aqi_status(self, aqi: int) -> str:
        """取得 AQI 狀態描述"""
        if aqi <= 50:
            return '良好'
        elif aqi <= 100:
            return '普通'
        elif aqi <= 150:
            return '對敏感族群不健康'
        else:
            return '不健康'
    
    def save_map(self, filename: str = "aqi_shelter_map.html", output_dir: Path = None):
        """
        儲存地圖
        
        Args:
            filename: 輸出檔案名稱
            output_dir: 輸出目錄
        """
        if self.map is None:
            raise ValueError("沒有地圖可儲存")
        
        if output_dir is None:
            output_dir = Path("data")
        
        output_dir.mkdir(exist_ok=True)
        output_path = output_dir / filename
        
        self.map.save(str(output_path))
        logger.info(f"地圖已儲存至 {output_path}")


class ShelterAQIAnalysis:
    """避難所空氣品質分析主類別"""
    
    def __init__(self, data_dir: str = "data", output_dir: str = "data"):
        """
        初始化分析類別
        
        Args:
            data_dir: 資料目錄路徑
            output_dir: 輸出目錄路徑
        """
        self.data_dir = Path(data_dir)
        self.output_dir = Path(output_dir)
        self.shelter_data = None
        self.audit_results = {}
        
        # 初始化各功能模組
        self.aqi_manager = AQIDataManager()
        self.coord_transformer = CoordinateTransformer() if PYPROJ_AVAILABLE else None
        
        # 確保輸出目錄存在
        self.output_dir.mkdir(exist_ok=True)
        
        logger.info(f"初始化 ShelterAQIAnalysis，資料目錄: {self.data_dir}")
    
    def perform_full_analysis(self, api_key: Optional[str] = None, use_simulation: bool = False) -> Dict:
        """
        執行完整分析流程
        
        Args:
            api_key: 環保署 API 金鑰
            use_simulation: 是否啟用模擬模式
            
        Returns:
            完整分析結果
        """
        logger.info("開始執行完整分析流程...")
        
        # 第一階段：資料載入與審計
        self.load_shelter_data()
        
        # 清理異常座標
        self._clean_invalid_coordinates()
        
        self.spatial_audit()
        self.semantic_analysis()
        
        # 第二階段：AQI 資料整合
        aqi_data = self.aqi_manager.fetch_aqi_data(use_api=bool(api_key))
        
        if use_simulation:
            self.aqi_manager.enable_simulation_mode()
        
        # 座標轉換（如需要）
        if self.coord_transformer:
            self.shelter_data = self.coord_transformer.auto_transform_coordinates(
                self.shelter_data, '經度', '緯度'
            )
        
        # 距離計算與風險評估
        matcher = NearestStationMatcher(self.shelter_data, aqi_data)
        distance_df = matcher.calculate_all_distances()
        
        # 風險分類
        exporter = RiskAssessmentExporter()
        risk_df = exporter.create_risk_labeled_dataframe(distance_df)
        
        # 匯出結果
        exporter.export_to_csv(risk_df, self.output_dir)
        
        # 地圖視覺化
        if FOLIUM_AVAILABLE:
            try:
                map_visualizer = AQIShelterMap(self.shelter_data, aqi_data)
                map_visualizer.create_base_map()
                map_visualizer.add_aqi_layer()
                map_visualizer.add_shelter_layer()
                map_visualizer.save_map(output_dir=self.output_dir)
            except Exception as e:
                logger.warning(f"地圖生成失敗: {e}")
        
        # 產生完整報告
        results = {
            'shelter_count': len(self.shelter_data),
            'aqi_stations': len(aqi_data),
            'risk_assessment': {
                'high_risk_count': len(risk_df[risk_df['risk_level'] == 'High Risk']),
                'warning_count': len(risk_df[risk_df['risk_level'] == 'Warning']),
                'moderate_count': len(risk_df[risk_df['risk_level'] == 'Moderate']),
                'low_risk_count': len(risk_df[risk_df['risk_level'] == 'Low Risk']),
                'unknown_count': len(risk_df[risk_df['risk_level'] == 'Unknown'])
            },
            'spatial_audit': self.audit_results.get('spatial_audit', {}),
            'semantic_analysis': self.audit_results.get('semantic_analysis', {})
        }
        
        # 保存完整報告
        report_path = self.output_dir / "full_analysis_report.json"
        with open(report_path, 'w', encoding='utf-8') as f:
            json.dump(results, f, ensure_ascii=False, indent=2, default=str)
        
        logger.info("完整分析流程執行完畢！")
        return results
    
    def _clean_invalid_coordinates(self):
        """清理無效座標"""
        original_count = len(self.shelter_data)
        
        # 移除經度或緯度為 0 或 NaN 的記錄
        valid_mask = (
            (self.shelter_data['經度'] != 0) & 
            (self.shelter_data['緯度'] != 0) &
            (pd.notna(self.shelter_data['經度'])) &
            (pd.notna(self.shelter_data['緯度'])) &
            (self.shelter_data['經度'] >= 119) &  # 台灣經度範圍
            (self.shelter_data['經度'] <= 122) &
            (self.shelter_data['緯度'] >= 21) &   # 台灣緯度範圍
            (self.shelter_data['緯度'] <= 26)
        )
        
        self.shelter_data = self.shelter_data[valid_mask].copy()
        
        cleaned_count = len(self.shelter_data)
        removed_count = original_count - cleaned_count
        
        if removed_count > 0:
            logger.info(f"清理無效座標: 移除 {removed_count} 筆記錄，保留 {cleaned_count} 筆有效記錄")
        else:
            logger.info(f"所有 {cleaned_count} 筆記錄座標均有效")
    
    def load_shelter_data(self, filename: str = "避難收容處所點位檔案v9.csv") -> pd.DataFrame:
        """
        讀取避難所 CSV 資料
        
        Args:
            filename: CSV 檔案名稱
            
        Returns:
            載入的 DataFrame
        """
        file_path = self.data_dir / filename
        
        try:
            # 嘗試不同編碼讀取
            encodings = ['utf-8', 'big5', 'gbk', 'latin1']
            
            for encoding in encodings:
                try:
                    self.shelter_data = pd.read_csv(file_path, encoding=encoding)
                    logger.info(f"成功使用 {encoding} 編碼讀取資料")
                    break
                except UnicodeDecodeError:
                    continue
            else:
                raise ValueError("無法使用任何編碼讀取檔案")
            
            # 基本資料檢查
            logger.info(f"資料形狀: {self.shelter_data.shape}")
            logger.info(f"欄位名稱: {list(self.shelter_data.columns)}")
            
            # 檢查必要欄位
            required_columns = ['經度', '緯度', '避難收容處所名稱']
            missing_columns = [col for col in required_columns if col not in self.shelter_data.columns]
            
            if missing_columns:
                raise ValueError(f"缺少必要欄位: {missing_columns}")
            
            # 資料型別轉換
            self.shelter_data['經度'] = pd.to_numeric(self.shelter_data['經度'], errors='coerce')
            self.shelter_data['緯度'] = pd.to_numeric(self.shelter_data['緯度'], errors='coerce')
            
            logger.info(f"成功載入 {len(self.shelter_data)} 筆避難所資料")
            return self.shelter_data
            
        except Exception as e:
            logger.error(f"載入資料失敗: {e}")
            raise
    
    def spatial_audit(self) -> Dict:
        """
        執行空間審計
        
        Returns:
            審計結果字典
        """
        if self.shelter_data is None:
            raise ValueError("請先載入資料")
        
        logger.info("開始空間審計...")
        
        audit_results = {
            'coordinate_system_check': self.coordinate_system_check(),
            'outlier_detection': self.outlier_detection(),
            'data_quality_summary': self.data_quality_summary()
        }
        
        self.audit_results['spatial_audit'] = audit_results
        
        # 保存審計報告
        report_path = self.output_dir / "spatial_audit_report.json"
        with open(report_path, 'w', encoding='utf-8') as f:
            json.dump(audit_results, f, ensure_ascii=False, indent=2, default=str)
        
        logger.info(f"空間審計完成，報告已保存至 {report_path}")
        return audit_results
    
    def coordinate_system_check(self) -> Dict:
        """
        檢查座標系統（EPSG:3826 vs EPSG:4326）
        
        Returns:
            座標系統檢查結果
        """
        logger.info("檢查座標系統...")
        
        # 移除缺失值
        valid_coords = self.shelter_data[['經度', '緯度']].dropna()
        
        # 台灣座標範圍檢查
        # EPSG:4326 (WGS84): 經度 119-123, 緯度 21-26
        # EPSG:3826 (TWD97): 經度 150000-350000, 緯度 2400000-2800000
        
        wgs84_bounds = {
            'lon_min': 119, 'lon_max': 123,
            'lat_min': 21, 'lat_max': 26
        }
        
        twd97_bounds = {
            'x_min': 150000, 'x_max': 350000,
            'y_min': 2400000, 'y_max': 2800000
        }
        
        # 檢查座標範圍
        wgs84_count = 0
        twd97_count = 0
        invalid_count = 0
        
        for _, row in valid_coords.iterrows():
            lon, lat = row['經度'], row['緯度']
            
            if (wgs84_bounds['lon_min'] <= lon <= wgs84_bounds['lon_max'] and 
                wgs84_bounds['lat_min'] <= lat <= wgs84_bounds['lat_max']):
                wgs84_count += 1
            elif (twd97_bounds['x_min'] <= lon <= twd97_bounds['x_max'] and 
                  twd97_bounds['y_min'] <= lat <= twd97_bounds['y_max']):
                twd97_count += 1
            else:
                invalid_count += 1
        
        total_valid = len(valid_coords)
        
        results = {
            'total_points': total_valid,
            'wgs84_points': wgs84_count,
            'twd97_points': twd97_count,
            'invalid_points': invalid_count,
            'coordinate_system': 'WGS84' if wgs84_count > twd97_count else 'TWD97',
            'mixed_systems': (wgs84_count > 0 and twd97_count > 0),
            'recommendations': []
        }
        
        # 產生建議
        if results['mixed_systems']:
            results['recommendations'].append("發現混合座標系統，建議統一轉換為 WGS84")
        
        if invalid_count > 0:
            results['recommendations'].append(f"發現 {invalid_count} 個無效座標點")
        
        logger.info(f"座標系統檢查完成: WGS84={wgs84_count}, TWD97={twd97_count}, 無效={invalid_count}")
        return results
    
    def outlier_detection(self) -> Dict:
        """
        檢測空間離群值
        
        Returns:
            離群值檢測結果
        """
        logger.info("檢測空間離群值...")
        
        valid_coords = self.shelter_data[['經度', '緯度']].dropna()
        
        # 使用 IQR 方法檢測離群值
        def detect_outliers_iqr(data):
            Q1 = data.quantile(0.25)
            Q3 = data.quantile(0.75)
            IQR = Q3 - Q1
            lower_bound = Q1 - 1.5 * IQR
            upper_bound = Q3 + 1.5 * IQR
            return (data < lower_bound) | (data > upper_bound)
        
        lon_outliers = detect_outliers_iqr(valid_coords['經度'])
        lat_outliers = detect_outliers_iqr(valid_coords['緯度'])
        
        # 任一座標為離群值即視為離群點
        spatial_outliers = lon_outliers | lat_outliers
        
        outlier_indices = valid_coords[spatial_outliers].index.tolist()
        outlier_count = len(outlier_indices)
        
        # 計算離群值統計
        results = {
            'total_points': len(valid_coords),
            'outlier_count': outlier_count,
            'outlier_percentage': (outlier_count / len(valid_coords)) * 100,
            'outlier_indices': outlier_indices,
            'longitude_outliers': lon_outliers.sum(),
            'latitude_outliers': lat_outliers.sum(),
            'recommendations': []
        }
        
        # 產生建議
        if outlier_count > 0:
            results['recommendations'].append(f"發現 {outlier_count} 個空間離群值，建議人工檢查")
        
        logger.info(f"離群值檢測完成: 發現 {outlier_count} 個離群點")
        return results
    
    def data_quality_summary(self) -> Dict:
        """
        資料品質摘要
        
        Returns:
            資料品質摘要
        """
        logger.info("生成資料品質摘要...")
        
        total_records = len(self.shelter_data)
        
        # 檢查各欄位的缺失值
        missing_values = self.shelter_data.isnull().sum()
        missing_percentage = (missing_values / total_records) * 100
        
        # 座標資料檢查
        coord_missing = self.shelter_data[['經度', '緯度']].isnull().any(axis=1).sum()
        valid_coords = total_records - coord_missing
        
        results = {
            'total_records': total_records,
            'valid_coordinates': valid_coords,
            'missing_coordinates': coord_missing,
            'coordinate_completeness': (valid_coords / total_records) * 100,
            'missing_values_by_column': missing_values.to_dict(),
            'missing_percentage_by_column': missing_percentage.to_dict(),
            'data_quality_score': (valid_coords / total_records) * 100  # 簡單的品質評分
        }
        
        logger.info(f"資料品質摘要: 完整度 {results['data_quality_score']:.1f}%")
        return results
    
    def semantic_analysis(self) -> Dict:
        """
        語意分析設施名稱
        
        Returns:
            語意分析結果
        """
        if self.shelter_data is None:
            raise ValueError("請先載入資料")
        
        logger.info("開始語意分析...")
        
        # 定義室內/室外關鍵字
        indoor_keywords = [
            '中心', '辦公處', '活動中心', '集會所', '教室', '禮堂', '體育館', 
            '圖書館', '社區中心', '村民活動中心', '里辦公處', '區公所',
            '學校', '國小', '國中', '高中', '大學', '教会', '教堂',
            '寺廟', '宮', '廟', '堂', '館', '大樓', '大廈', '市場',
            '醫院', '診所', '消防局', '警察局', '郵局'
        ]
        
        outdoor_keywords = [
            '廣場', '公園', '操場', '球場', '停車場', '河濱', '海灘',
            '草地', '空地', '營地', '露營區', '戶外'
        ]
        
        # 執行語意分析
        results = self.add_is_indoor_column(indoor_keywords, outdoor_keywords)
        
        # 保存語意分析報告
        report_path = self.output_dir / "semantic_analysis_report.json"
        with open(report_path, 'w', encoding='utf-8') as f:
            json.dump(results, f, ensure_ascii=False, indent=2, default=str)
        
        logger.info(f"語意分析完成，報告已保存至 {report_path}")
        return results
    
    def add_is_indoor_column(self, indoor_keywords: List[str], outdoor_keywords: List[str]) -> Dict:
        """
        新增 is_indoor 欄位
        
        Args:
            indoor_keywords: 室內關鍵字列表
            outdoor_keywords: 室外關鍵字列表
            
        Returns:
            分析結果
        """
        logger.info("新增 is_indoor 欄位...")
        
        def classify_facility(name):
            if pd.isna(name):
                return 'unknown'
            
            name = str(name).lower()
            
            # 檢查室內關鍵字
            for keyword in indoor_keywords:
                if keyword in name:
                    return 'indoor'
            
            # 檢查室外關鍵字
            for keyword in outdoor_keywords:
                if keyword in name:
                    return 'outdoor'
            
            return 'unknown'
        
        # 套用分類
        self.shelter_data['is_indoor'] = self.shelter_data['避難收容處所名稱'].apply(classify_facility)
        
        # 統計結果
        classification_counts = self.shelter_data['is_indoor'].value_counts().to_dict()
        
        # 與原有室內/室外欄位比較（如果存在）
        comparison = {}
        if '室內' in self.shelter_data.columns:
            indoor_col_comparison = pd.crosstab(
                self.shelter_data['室內'], 
                self.shelter_data['is_indoor'], 
                margins=True
            )
            comparison['indoor_column_comparison'] = indoor_col_comparison.to_dict()
        
        results = {
            'classification_counts': classification_counts,
            'indoor_keywords_used': indoor_keywords,
            'outdoor_keywords_used': outdoor_keywords,
            'total_classified': len(self.shelter_data),
            'known_classification': sum([count for key, count in classification_counts.items() if key != 'unknown']),
            'unknown_classification': classification_counts.get('unknown', 0),
            'classification_accuracy': (sum([count for key, count in classification_counts.items() if key != 'unknown']) / len(self.shelter_data)) * 100,
            'comparison_with_existing_columns': comparison
        }
        
        logger.info(f"分類完成: 室內={classification_counts.get('indoor', 0)}, 室外={classification_counts.get('outdoor', 0)}, 未知={classification_counts.get('unknown', 0)}")
        return results
    
    def generate_report(self) -> Dict:
        """
        產生完整分析報告
        
        Returns:
            完整報告字典
        """
        logger.info("產生完整分析報告...")
        
        if not self.audit_results:
            logger.warning("沒有審計結果，請先執行相關分析")
        
        report = {
            'analysis_summary': {
                'total_shelters': len(self.shelter_data) if self.shelter_data is not None else 0,
                'analysis_date': pd.Timestamp.now().isoformat(),
                'data_source': '避難收容處所點位檔案v9.csv'
            },
            'spatial_audit_results': self.audit_results.get('spatial_audit', {}),
            'semantic_analysis_results': self.audit_results.get('semantic_analysis', {}),
            'recommendations': self._generate_recommendations()
        }
        
        # 保存完整報告
        report_path = self.output_dir / "full_analysis_report.json"
        with open(report_path, 'w', encoding='utf-8') as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
        
        logger.info(f"完整報告已保存至 {report_path}")
        return report
    
    def _generate_recommendations(self) -> List[str]:
        """
        生成綜合建議
        
        Returns:
            建議列表
        """
        recommendations = []
        
        if 'spatial_audit' in self.audit_results:
            spatial = self.audit_results['spatial_audit']
            
            # 座標系統建議
            coord_check = spatial.get('coordinate_system_check', {})
            if coord_check.get('mixed_systems'):
                recommendations.append("統一座標系統為 WGS84 (EPSG:4326)")
            
            # 離群值建議
            outlier = spatial.get('outlier_detection', {})
            if outlier.get('outlier_count', 0) > 0:
                recommendations.append(f"檢查並處理 {outlier['outlier_count']} 個空間離群值")
            
            # 資料品質建議
            quality = spatial.get('data_quality_summary', {})
            if quality.get('coordinate_completeness', 100) < 95:
                recommendations.append("改善座標資料完整性")
        
        if 'semantic_analysis' in self.audit_results:
            semantic = self.audit_results['semantic_analysis']
            
            # 語意分析建議
            if semantic.get('unknown_classification', 0) > 0:
                recommendations.append(f"人工標註 {semantic['unknown_classification']} 個未知類型設施")
        
        return recommendations
    
    def save_cleaned_data(self, filename: str = "shelter_data_cleaned.csv") -> None:
        """
        保存清理後的資料
        
        Args:
            filename: 輸出檔案名稱
        """
        if self.shelter_data is None:
            raise ValueError("沒有資料可保存")
        
        output_path = self.output_dir / filename
        self.shelter_data.to_csv(output_path, index=False, encoding='utf-8-sig')
        logger.info(f"清理後資料已保存至 {output_path}")


def main():
    """主執行函數"""
    try:
        # 初始化分析器
        analyzer = ShelterAQIAnalysis()
        
        # 執行完整分析（使用模擬 AQI 資料和情境模擬）
        results = analyzer.perform_full_analysis(
            api_key=None,  # 可在此設定環保署 API 金鑰
            use_simulation=True  # 啟用情境模擬
        )
        
        # 顯示結果摘要
        print("\n" + "="*50)
        print("分析結果摘要")
        print("="*50)
        print(f"避難所總數: {results['shelter_count']}")
        print(f"AQI 測站數: {results['aqi_stations']}")
        
        risk_assessment = results['risk_assessment']
        print(f"\n風險分類統計:")
        print(f"  高風險 (High Risk): {risk_assessment['high_risk_count']}")
        print(f"  警告 (Warning): {risk_assessment['warning_count']}")
        print(f"  中等 (Moderate): {risk_assessment['moderate_count']}")
        print(f"  低風險 (Low Risk): {risk_assessment['low_risk_count']}")
        print(f"  未知 (Unknown): {risk_assessment['unknown_count']}")
        
        print("\n輸出檔案:")
        print("  - shelter_risk_assessment.csv (風險評估結果)")
        print("  - aqi_shelter_map.html (互動式地圖)")
        print("  - full_analysis_report.json (完整分析報告)")
        print("  - shelter_data_cleaned.csv (清理後避難所資料)")
        
        logger.info("第二階段分析完成！")
        
    except Exception as e:
        logger.error(f"執行失敗: {e}")
        raise


if __name__ == "__main__":
    main()

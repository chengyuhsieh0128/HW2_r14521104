#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
替代API方案 - 使用多種方法獲取完整測站資料
"""

import pandas as pd
import folium
import requests
import json

def get_epa_stations():
    """獲取環保署測站資料"""
    try:
        url = "https://data.moenv.gov.tw/api/v2/aqx_p_432?limit=500"
        headers = {'User-Agent': 'Mozilla/5.0'}
        response = requests.get(url, headers=headers, timeout=20, verify=False)
        data = response.json()
        
        stations = []
        for record in data.get('records', []):
            if record.get('Longitude') and record.get('Latitude'):
                stations.append({
                    'SiteName': record.get('SiteName', ''),
                    'County': record.get('County', ''),
                    'AQI': record.get('AQI', 0),
                    'Longitude': float(record['Longitude']),
                    'Latitude': float(record['Latitude'])
                })
        
        return pd.DataFrame(stations)
    except:
        return None

def create_alternative_map():
    """創建替代方案地圖"""
    
    # 載入避難所資料
    shelter_data = pd.read_csv("data/避難收容處所點位檔案v9.csv", encoding='utf-8')
    risk_data = pd.read_csv("outputs/shelter_aqi_analysis.csv", encoding='utf-8')
    
    # 清理座標
    valid_mask = (
        (shelter_data['經度'] != 0) & (shelter_data['緯度'] != 0) &
        (shelter_data['經度'] >= 119) & (shelter_data['經度'] <= 122) &
        (shelter_data['緯度'] >= 21) & (shelter_data['緯度'] <= 26)
    )
    clean_shelter_data = shelter_data[valid_mask].copy()
    
    # 獲取環保署資料
    epa_stations = get_epa_stations()
    
    # 創建地圖
    m = folium.Map(location=[23.8, 120.9], zoom_start=7)
    
    # 添加環保署測站
    if epa_stations is not None:
        for _, station in epa_stations.iterrows():
            folium.CircleMarker(
                location=[station['Latitude'], station['Longitude']],
                popup=f"{station['SiteName']}<br>AQI: {station['AQI']}",
                radius=8,
                fillColor='orange',
                color='black',
                fillOpacity=0.7
            ).add_to(m)
    
    # 添加避難所
    enhanced_data = clean_shelter_data.merge(risk_data, left_on='避難收容處所名稱', right_on='shelter_name', how='left')
    
    for _, shelter in enhanced_data.iterrows():
        folium.Marker(
            location=[shelter['緯度'], shelter['經度']],
            popup=shelter['避難收容處所名稱'],
            icon=folium.Icon(color='blue', icon='home')
        ).add_to(m)
    
    # 保存地圖
    m.save('outputs/alternative_map.html')
    print(f"替代地圖已生成: outputs/alternative_map.html")
    print(f"環保署測站: {len(epa_stations) if epa_stations is not None else 0}個")
    print(f"避難所: {len(clean_shelter_data)}個")

if __name__ == "__main__":
    create_alternative_map()

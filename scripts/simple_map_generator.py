#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
簡化版地圖生成器 - 解決地圖顯示問題
"""

import pandas as pd
import folium
from pathlib import Path
import json

def create_simple_map():
    """創建簡化版地圖"""
    
    # 讀取風險評估資料
    risk_df = pd.read_csv("data/shelter_risk_assessment.csv")
    
    # 讀取 AQI 資料
    aqi_data = [
        {'SiteName': '基隆', 'County': '基隆市', 'AQI': 45, 'Longitude': 121.7, 'Latitude': 25.1},
        {'SiteName': '台北', 'County': '台北市', 'AQI': 55, 'Longitude': 121.5, 'Latitude': 25.0},
        {'SiteName': '新北', 'County': '新北市', 'AQI': 62, 'Longitude': 121.4, 'Latitude': 25.0},
        {'SiteName': '桃園', 'County': '桃園市', 'AQI': 48, 'Longitude': 121.3, 'Latitude': 24.9},
        {'SiteName': '新竹', 'County': '新竹市', 'AQI': 38, 'Longitude': 120.9, 'Latitude': 24.8},
        {'SiteName': '台中', 'County': '台中市', 'AQI': 72, 'Longitude': 120.6, 'Latitude': 24.1},
        {'SiteName': '高雄', 'County': '高雄市', 'AQI': 78, 'Longitude': 120.3, 'Latitude': 22.6},
    ]
    aqi_df = pd.DataFrame(aqi_data)
    
    # 創建地圖
    m = folium.Map(
        location=[23.8, 120.9],
        zoom_start=7,
        tiles='OpenStreetMap'
    )
    
    # 新增 AQI 測站圖層
    aqi_group = folium.FeatureGroup(name="AQI 測站")
    
    for _, station in aqi_df.iterrows():
        aqi = station['AQI']
        if aqi <= 50:
            color = 'green'
        elif aqi <= 100:
            color = 'orange'
        else:
            color = 'red'
        
        folium.CircleMarker(
            location=[station['Latitude'], station['Longitude']],
            radius=10,
            popup=f"<b>{station['SiteName']}</b><br>AQI: {aqi}<br>狀態: {'良好' if aqi <= 50 else '普通' if aqi <= 100 else '不健康'}",
            color='black',
            weight=2,
            fillColor=color,
            fillOpacity=0.8
        ).add_to(aqi_group)
    
    aqi_group.add_to(m)
    
    # 新增避難所圖層（取前100個避免過多）
    shelter_group = folium.FeatureGroup(name="避難所 (前100個)")
    
    for _, shelter in risk_df.head(100).iterrows():
        if pd.isna(shelter['shelter_lat']) or pd.isna(shelter['shelter_lon']):
            continue
        
        is_indoor = shelter['is_indoor']
        if is_indoor == 'indoor':
            icon_color = 'blue'
            icon_name = 'home'
        elif is_indoor == 'outdoor':
            icon_color = 'green'
            icon_name = 'tree'
        else:
            icon_color = 'gray'
            icon_name = 'question-sign'
        
        risk_level = shelter['risk_level']
        popup_text = f"""
        <b>{shelter['shelter_name']}</b><br>
        類型: {is_indoor}<br>
        最近測站: {shelter['nearest_station']}<br>
        測站AQI: {shelter['station_aqi']}<br>
        距離: {shelter['distance_to_station']:.1f} km<br>
        風險等級: {risk_level}
        """
        
        folium.Marker(
            location=[shelter['shelter_lat'], shelter['shelter_lon']],
            popup=popup_text,
            icon=folium.Icon(color=icon_color, icon=icon_name, prefix='glyphicon')
        ).add_to(shelter_group)
    
    shelter_group.add_to(m)
    
    # 新增圖層控制
    folium.LayerControl().add_to(m)
    
    # 新增統計資訊
    stats = {
        'total_shelters': len(risk_df),
        'high_risk': len(risk_df[risk_df['risk_level'] == 'High Risk']),
        'warning': len(risk_df[risk_df['risk_level'] == 'Warning']),
        'moderate': len(risk_df[risk_df['risk_level'] == 'Moderate']),
        'low_risk': len(risk_df[risk_df['risk_level'] == 'Low Risk'])
    }
    
    stats_html = f"""
    <div style="position: fixed; 
                bottom: 50px; left: 50px; width: 250px; height: 120px; 
                background-color: white; border:2px solid grey; z-index:9999; 
                font-size:14px; padding: 10px">
    <h4>統計資訊</h4>
    <b>避難所總數:</b> {stats['total_shelters']}<br>
    <b>高風險:</b> {stats['high_risk']}<br>
    <b>警告:</b> {stats['warning']}<br>
    <b>中等:</b> {stats['moderate']}<br>
    <b>低風險:</b> {stats['low_risk']}
    </div>
    """
    
    m.get_root().html.add_child(folium.Element(stats_html))
    
    # 保存地圖
    m.save('data/simple_aqi_shelter_map.html')
    print("簡化版地圖已生成: data/simple_aqi_shelter_map.html")
    
    return m

if __name__ == "__main__":
    create_simple_map()

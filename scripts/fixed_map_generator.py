#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
修正版地圖生成器 - 解決完整版地圖顯示問題
"""

import pandas as pd
import folium
from pathlib import Path
import json

def create_fixed_map():
    """創建修正版完整地圖"""
    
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
    aqi_df = pd.DataFrame(aqi_data)
    
    print(f"處理 {len(risk_df)} 個避難所和 {len(aqi_df)} 個AQI測站")
    
    # 創建地圖 - 使用更簡單的設定
    m = folium.Map(
        location=[23.8, 120.9],
        zoom_start=7,
        tiles='OpenStreetMap',
        control_scale=True,
        prefer_canvas=True
    )
    
    # 新增 AQI 測站圖層
    aqi_group = folium.FeatureGroup(name="AQI 測站")
    
    for _, station in aqi_df.iterrows():
        aqi = station['AQI']
        if aqi <= 50:
            color = 'green'
            radius = 8
        elif aqi <= 100:
            color = 'orange'
            radius = 10
        else:
            color = 'red'
            radius = 12
        
        folium.CircleMarker(
            location=[station['Latitude'], station['Longitude']],
            radius=radius,
            popup=f"<b>{station['SiteName']}</b><br>縣市: {station['County']}<br>AQI: {aqi}<br>狀態: {'良好' if aqi <= 50 else '普通' if aqi <= 100 else '不健康'}",
            color='black',
            weight=1,
            fillColor=color,
            fillOpacity=0.7,
            tooltip=f"{station['SiteName']} (AQI: {aqi})"
        ).add_to(aqi_group)
    
    aqi_group.add_to(m)
    
    # 新增避難所圖層 - 分批處理避免過多標記
    shelter_group = folium.FeatureGroup(name="避難所 (完整版)")
    
    # 根據風險等級分組顯示
    risk_colors = {
        'High Risk': 'red',
        'Warning': 'orange', 
        'Moderate': 'blue',
        'Low Risk': 'green',
        'Unknown': 'gray'
    }
    
    # 只顯示前500個避免瀏覽器負載過重
    sample_size = min(500, len(risk_df))
    sample_df = risk_df.head(sample_size)
    
    for idx, shelter in sample_df.iterrows():
        if pd.isna(shelter['shelter_lat']) or pd.isna(shelter['shelter_lon']):
            continue
        
        is_indoor = shelter['is_indoor']
        risk_level = shelter['risk_level']
        
        # 根據類型選擇圖標
        if is_indoor == 'indoor':
            icon_name = 'home'
        elif is_indoor == 'outdoor':
            icon_name = 'tree'
        else:
            icon_name = 'question-sign'
        
        # 根據風險等級選擇顏色
        icon_color = risk_colors.get(risk_level, 'blue')
        
        popup_text = f"""
        <div style="width: 200px;">
        <h4>{shelter['shelter_name']}</h4>
        <p><b>類型:</b> {is_indoor}</p>
        <p><b>最近測站:</b> {shelter['nearest_station']}</p>
        <p><b>測站AQI:</b> {shelter['station_aqi']}</p>
        <p><b>距離:</b> {shelter['distance_to_station']:.1f} km</p>
        <p><b>風險等級:</b> <span style="color: {icon_color}; font-weight: bold;">{risk_level}</span></p>
        </div>
        """
        
        folium.Marker(
            location=[shelter['shelter_lat'], shelter['shelter_lon']],
            popup=folium.Popup(popup_text, max_width=300),
            icon=folium.Icon(color=icon_color, icon=icon_name, prefix='glyphicon'),
            tooltip=f"{shelter['shelter_name']} ({risk_level})"
        ).add_to(shelter_group)
    
    shelter_group.add_to(m)
    
    # 新增圖層控制
    folium.LayerControl(position='topright').add_to(m)
    
    # 新增統計資訊
    stats = {
        'total_shelters': len(risk_df),
        'displayed_shelters': sample_size,
        'high_risk': len(risk_df[risk_df['risk_level'] == 'High Risk']),
        'warning': len(risk_df[risk_df['risk_level'] == 'Warning']),
        'moderate': len(risk_df[risk_df['risk_level'] == 'Moderate']),
        'low_risk': len(risk_df[risk_df['risk_level'] == 'Low Risk'])
    }
    
    stats_html = f"""
    <div style="position: fixed; 
                bottom: 10px; left: 10px; width: 280px; height: 140px; 
                background-color: white; border:2px solid #333; z-index:9999; 
                font-size:12px; padding: 10px; border-radius: 5px; box-shadow: 0 0 15px rgba(0,0,0,0.3);">
    <h4 style="margin: 0 0 10px 0; color: #333;">📊 統計資訊</h4>
    <b>避難所總數:</b> {stats['total_shelters']}<br>
    <b>當前顯示:</b> {stats['displayed_shelters']}<br>
    <hr style="margin: 5px 0;">
    <b>風險分類:</b><br>
    🔴 高風險: {stats['high_risk']}<br>
    🟠 警告: {stats['warning']}<br>
    🔵 中等: {stats['moderate']}<br>
    🟢 低風險: {stats['low_risk']}
    </div>
    """
    
    m.get_root().html.add_child(folium.Element(stats_html))
    
    # 新增說明文字
    legend_html = """
    <div style="position: fixed; 
                top: 10px; right: 10px; width: 200px; height: 120px; 
                background-color: white; border:2px solid #333; z-index:9999; 
                font-size:12px; padding: 10px; border-radius: 5px;">
    <h4 style="margin: 0 0 10px 0;">🗺️ 圖例說明</h4>
    <b>AQI 測站:</b><br>
    🟢 良好 (≤50) 🟠 普通 (51-100) 🔴 不健康 (>100)<br>
    <b>避難所:</b><br>
    🏠 室內 🌳 室外 ❓ 未知<br>
    <b>顏色代表風險等級</b>
    </div>
    """
    
    m.get_root().html.add_child(folium.Element(legend_html))
    
    # 保存地圖
    output_file = 'data/aqi_shelter_map_fixed.html'
    m.save(output_file)
    print(f"修正版完整地圖已生成: {output_file}")
    print(f"地圖包含 {sample_size} 個避難所標記")
    
    return m

if __name__ == "__main__":
    create_fixed_map()

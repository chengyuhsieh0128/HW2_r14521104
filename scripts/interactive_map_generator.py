#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
互動式縣市分類地圖生成器 - 讓使用者選擇特定縣市查看所有避難所
"""

import pandas as pd
import folium
from pathlib import Path
import json

def create_interactive_map():
    """創建按縣市分類的互動式地圖"""
    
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
    
    # 從避難所資料中提取縣市資訊
    original_shelter_data = pd.read_csv("data/避難收容處所點位檔案v9.csv", encoding='utf-8')
    
    # 清理無效座標
    valid_mask = (
        (original_shelter_data['經度'] != 0) & 
        (original_shelter_data['緯度'] != 0) &
        (pd.notna(original_shelter_data['經度'])) &
        (pd.notna(original_shelter_data['緯度'])) &
        (original_shelter_data['經度'] >= 119) &
        (original_shelter_data['經度'] <= 122) &
        (original_shelter_data['緯度'] >= 21) &
        (original_shelter_data['緯度'] <= 26)
    )
    clean_shelter_data = original_shelter_data[valid_mask].copy()
    
    # 新增風險評估資料到原始資料
    clean_shelter_data = clean_shelter_data.merge(
        risk_df[['shelter_name', 'is_indoor', 'risk_level', 'risk_description', 'risk_color']], 
        left_on='避難收容處所名稱', 
        right_on='shelter_name', 
        how='left'
    )
    
    # 按縣市統計避難所數量
    county_stats = clean_shelter_data.groupby('縣市及鄉鎮市區').agg({
        '避難收容處所名稱': 'count',
        '經度': ['min', 'max'],
        '緯度': ['min', 'max']
    }).round(4)
    
    county_stats.columns = ['避難所數量', '最小經度', '最大經度', '最小緯度', '最大緯度']
    county_stats = county_stats.reset_index()
    county_stats = county_stats.sort_values('避難所數量', ascending=False)
    
    print("縣市避難所統計:")
    print(county_stats[['縣市及鄉鎮市區', '避難所數量']].head(10))
    
    # 創建地圖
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
    
    # 風險等級顏色對應
    risk_colors = {
        'High Risk': 'red',
        'Warning': 'orange', 
        'Moderate': 'blue',
        'Low Risk': 'green',
        'Unknown': 'gray'
    }
    
    # 為每個縣市創建圖層
    top_counties = county_stats.head(20)  # 取前20個避難所最多的縣市
    
    for _, county_info in top_counties.iterrows():
        county_name = county_info['縣市及鄉鎮市區']
        shelter_count = county_info['避難所數量']
        
        # 篩選該縣市的避難所
        county_shelters = clean_shelter_data[
            clean_shelter_data['縣市及鄉鎮市區'] == county_name
        ]
        
        if len(county_shelters) == 0:
            continue
        
        # 創建該縣市的圖層
        county_group = folium.FeatureGroup(name=f"{county_name} ({shelter_count}個)")
        
        for _, shelter in county_shelters.iterrows():
            if pd.isna(shelter['緯度']) or pd.isna(shelter['經度']):
                continue
            
            is_indoor = shelter.get('is_indoor', 'unknown')
            risk_level = shelter.get('risk_level', 'Unknown')
            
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
            <div style="width: 220px;">
            <h4>{shelter['避難收容處所名稱']}</h4>
            <p><b>類型:</b> {is_indoor}</p>
            <p><b>地址:</b> {shelter.get('避難收容處所地址', '未知')}</p>
            <p><b>收容人數:</b> {shelter.get('預計收容人數', '未知')}</p>
            <p><b>風險等級:</b> <span style="color: {icon_color}; font-weight: bold;">{risk_level}</span></p>
            </div>
            """
            
            folium.Marker(
                location=[shelter['緯度'], shelter['經度']],
                popup=folium.Popup(popup_text, max_width=300),
                icon=folium.Icon(color=icon_color, icon=icon_name, prefix='glyphicon'),
                tooltip=f"{shelter['避難收容處所名稱']} ({risk_level})"
            ).add_to(county_group)
        
        county_group.add_to(m)
    
    # 新增圖層控制
    folium.LayerControl(position='topright', collapsed=False).add_to(m)
    
    # 新增統計資訊
    total_stats = {
        'total_counties': len(county_stats),
        'total_shelters': len(clean_shelter_data),
        'high_risk': len(clean_shelter_data[clean_shelter_data['risk_level'] == 'High Risk']),
        'warning': len(clean_shelter_data[clean_shelter_data['risk_level'] == 'Warning']),
        'moderate': len(clean_shelter_data[clean_shelter_data['risk_level'] == 'Moderate']),
        'low_risk': len(clean_shelter_data[clean_shelter_data['risk_level'] == 'Low Risk'])
    }
    
    stats_html = f"""
    <div style="position: fixed; 
                bottom: 10px; left: 10px; width: 300px; height: 160px; 
                background-color: white; border:2px solid #333; z-index:9999; 
                font-size:12px; padding: 10px; border-radius: 5px; box-shadow: 0 0 15px rgba(0,0,0,0.3);">
    <h4 style="margin: 0 0 10px 0; color: #333;">📊 統計資訊</h4>
    <b>縣市數量:</b> {total_stats['total_counties']}<br>
    <b>避難所總數:</b> {total_stats['total_shelters']}<br>
    <hr style="margin: 5px 0;">
    <b>風險分類:</b><br>
    🔴 高風險: {total_stats['high_risk']}<br>
    🟠 警告: {total_stats['warning']}<br>
    🔵 中等: {total_stats['moderate']}<br>
    🟢 低風險: {total_stats['low_risk']}
    </div>
    """
    
    m.get_root().html.add_child(folium.Element(stats_html))
    
    # 新增使用說明
    instructions_html = """
    <div style="position: fixed; 
                top: 10px; left: 10px; width: 250px; height: 100px; 
                background-color: white; border:2px solid #333; z-index:9999; 
                font-size:12px; padding: 10px; border-radius: 5px;">
    <h4 style="margin: 0 0 10px 0;">🗺️ 使用說明</h4>
    <b>圖層控制:</b><br>
    ☑️ AQI測站 - 空氣品質監測站<br>
    ☑️ 縣市圖層 - 選擇特定縣市查看<br>
    <b>圖標說明:</b><br>
    🏠 室內 🌳 室外 ❓ 未知<br>
    <b>顏色代表風險等級</b>
    </div>
    """
    
    m.get_root().html.add_child(folium.Element(instructions_html))
    
    # 保存地圖
    output_file = 'data/interactive_aqi_shelter_map.html'
    m.save(output_file)
    print(f"互動式縣市分類地圖已生成: {output_file}")
    print(f"包含 {total_stats['total_counties']} 個縣市圖層")
    
    return m

if __name__ == "__main__":
    create_interactive_map()

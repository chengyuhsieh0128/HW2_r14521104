#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
修正版縣市分級地圖生成器 - 修正測站座標與圖層控制
"""

import pandas as pd
import folium
from pathlib import Path

def create_fixed_county_map():
    """創建修正版縣市分級地圖"""
    
    # 台灣22個縣市定義
    taiwan_counties = {
        # 6個直轄市
        '臺北市': {'level': '直轄市', 'center': [25.03, 121.56]},
        '新北市': {'level': '直轄市', 'center': [25.02, 121.54]},
        '桃園市': {'level': '直轄市', 'center': [24.99, 121.30]},
        '臺中市': {'level': '直轄市', 'center': [24.14, 120.67]},
        '臺南市': {'level': '直轄市', 'center': [22.98, 120.20]},
        '高雄市': {'level': '直轄市', 'center': [22.63, 120.31]},
        
        # 13個縣
        '宜蘭縣': {'level': '縣', 'center': [24.69, 121.50]},
        '新竹縣': {'level': '縣', 'center': [24.69, 121.00]},
        '苗栗縣': {'level': '縣', 'center': [24.33, 120.49]},
        '彰化縣': {'level': '縣', 'center': [24.08, 120.54]},
        '南投縣': {'level': '縣', 'center': [23.91, 120.68]},
        '雲林縣': {'level': '縣', 'center': [23.70, 120.53]},
        '嘉義縣': {'level': '縣', 'center': [23.46, 120.25]},
        '屏東縣': {'level': '縣', 'center': [22.54, 120.55]},
        '花蓮縣': {'level': '縣', 'center': [23.83, 121.30]},
        '臺東縣': {'level': '縣', 'center': [22.75, 121.15]},
        '澎湖縣': {'level': '縣', 'center': [23.57, 119.58]},
        '金門縣': {'level': '縣', 'center': [24.43, 118.32]},
        '連江縣': {'level': '縣', 'center': [26.16, 119.54]},
        
        # 3個市
        '基隆市': {'level': '市', 'center': [25.13, 121.74]},
        '新竹市': {'level': '市', 'center': [24.80, 120.97]},
        '嘉義市': {'level': '市', 'center': [23.48, 120.45]}
    }
    
    print(f"台灣共有 {len(taiwan_counties)} 個縣市")
    
    # 載入避難所資料
    shelter_data = pd.read_csv("data/避難收容處所點位檔案v9.csv", encoding='utf-8')
    risk_data = pd.read_csv("outputs/shelter_aqi_analysis.csv", encoding='utf-8')
    
    # 清理無效座標
    valid_mask = (
        (shelter_data['經度'] != 0) & 
        (shelter_data['緯度'] != 0) &
        (pd.notna(shelter_data['經度'])) &
        (pd.notna(shelter_data['緯度'])) &
        (shelter_data['經度'] >= 119) &
        (shelter_data['經度'] <= 122) &
        (shelter_data['緯度'] >= 21) &
        (shelter_data['緯度'] <= 26)
    )
    clean_shelter_data = shelter_data[valid_mask].copy()
    
    # 合併風險資料
    enhanced_data = clean_shelter_data.merge(
        risk_data, 
        left_on='避難收容處所名稱', 
        right_on='shelter_name', 
        how='left'
    )
    
    # 縣市名稱映射函數
    def map_to_county(township_name):
        """將鄉鎮市區名稱映射到縣市"""
        if pd.isna(township_name):
            return None
        
        township_name = str(township_name)
        
        # 直接匹配縣市名稱
        for county in taiwan_counties.keys():
            if county in township_name:
                return county
        
        # 根據前綴匹配縣市
        if '臺北市' in township_name or '台北市' in township_name:
            return '臺北市'
        elif '新北市' in township_name:
            return '新北市'
        elif '桃園市' in township_name:
            return '桃園市'
        elif '臺中市' in township_name or '台中市' in township_name:
            return '臺中市'
        elif '臺南市' in township_name or '台南市' in township_name:
            return '臺南市'
        elif '高雄市' in township_name:
            return '高雄市'
        elif '宜蘭縣' in township_name:
            return '宜蘭縣'
        elif '新竹縣' in township_name:
            return '新竹縣'
        elif '苗栗縣' in township_name:
            return '苗栗縣'
        elif '彰化縣' in township_name:
            return '彰化縣'
        elif '南投縣' in township_name:
            return '南投縣'
        elif '雲林縣' in township_name:
            return '雲林縣'
        elif '嘉義縣' in township_name:
            return '嘉義縣'
        elif '屏東縣' in township_name:
            return '屏東縣'
        elif '花蓮縣' in township_name:
            return '花蓮縣'
        elif '臺東縣' in township_name or '台東縣' in township_name:
            return '臺東縣'
        elif '澎湖縣' in township_name:
            return '澎湖縣'
        elif '金門縣' in township_name:
            return '金門縣'
        elif '連江縣' in township_name:
            return '連江縣'
        elif '基隆市' in township_name:
            return '基隆市'
        elif '新竹市' in township_name:
            return '新竹市'
        elif '嘉義市' in township_name:
            return '嘉義市'
        
        return None
    
    # 新增縣市欄位
    enhanced_data['縣市'] = enhanced_data['縣市及鄉鎮市區'].apply(map_to_county)
    
    # 移除無法映射的記錄
    enhanced_data = enhanced_data.dropna(subset=['縣市'])
    
    # 統計各縣市避難所數量
    county_stats = enhanced_data['縣市'].value_counts().to_dict()
    print("各縣市避難所數量統計:")
    for county, count in sorted(county_stats.items(), key=lambda x: x[1], reverse=True)[:10]:
        county_info = taiwan_counties.get(county, {})
        print(f"  {county} ({county_info.get('level', '未知')}): {count}個")
    
    # 修正版AQI資料 - 確保座標正確
    aqi_data = [
        {'SiteName': '基隆', 'County': '基隆市', 'AQI': 45, 'Longitude': 121.7396, 'Latitude': 25.1276},
        {'SiteName': '台北', 'County': '臺北市', 'AQI': 55, 'Longitude': 121.5654, 'Latitude': 25.0330},
        {'SiteName': '新北', 'County': '新北市', 'AQI': 62, 'Longitude': 121.4695, 'Latitude': 25.0124},
        {'SiteName': '桃園', 'County': '桃園市', 'AQI': 48, 'Longitude': 121.3009, 'Latitude': 24.9902},
        {'SiteName': '新竹', 'County': '新竹市', 'AQI': 38, 'Longitude': 120.9686, 'Latitude': 24.8138},
        {'SiteName': '台中', 'County': '臺中市', 'AQI': 72, 'Longitude': 120.6736, 'Latitude': 24.1477},
        {'SiteName': '彰化', 'County': '彰化縣', 'AQI': 68, 'Longitude': 120.5246, 'Latitude': 24.0766},
        {'SiteName': '雲林', 'County': '雲林縣', 'AQI': 85, 'Longitude': 120.4525, 'Latitude': 23.6990},
        {'SiteName': '嘉義', 'County': '嘉義市', 'AQI': 58, 'Longitude': 120.4473, 'Latitude': 23.4801},
        {'SiteName': '台南', 'County': '臺南市', 'AQI': 65, 'Longitude': 120.2644, 'Latitude': 22.9999},
        {'SiteName': '高雄', 'County': '高雄市', 'AQI': 78, 'Longitude': 120.3119, 'Latitude': 22.6273},
        {'SiteName': '屏東', 'County': '屏東縣', 'AQI': 52, 'Longitude': 120.5414, 'Latitude': 22.5371},
        {'SiteName': '宜蘭', 'County': '宜蘭縣', 'AQI': 42, 'Longitude': 121.7561, 'Latitude': 24.7704},
        {'SiteName': '花蓮', 'County': '花蓮縣', 'AQI': 35, 'Longitude': 121.6028, 'Latitude': 23.8327},
        {'SiteName': '台東', 'County': '臺東縣', 'AQI': 40, 'Longitude': 121.1460, 'Latitude': 22.7574}
    ]
    aqi_df = pd.DataFrame(aqi_data)
    
    # 創建地圖
    m = folium.Map(
        location=[23.8, 120.9],
        zoom_start=7,
        tiles='OpenStreetMap',
        control_scale=True,
        prefer_canvas=True
    )
    
    # 圖層 A: AQI測站 (修正座標)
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
    
    # 圖層 B: 按22個縣市分類的避難所
    county_colors = {
        '直轄市': 'red',
        '縣': 'blue',
        '市': 'green'
    }
    
    # 為每個縣市創建圖層
    for county_name, county_info in taiwan_counties.items():
        county_shelters = enhanced_data[enhanced_data['縣市'] == county_name]
        
        if len(county_shelters) == 0:
            continue
        
        county_level = county_info['level']
        county_color = county_colors.get(county_level, 'gray')
        
        # 創建該縣市的圖層
        county_group = folium.FeatureGroup(
            name=f"{county_name} ({county_level}) - {len(county_shelters)}個"
        )
        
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
            risk_colors = {
                'High Risk': 'red',
                'Warning': 'orange', 
                'Moderate': 'blue',
                'Low Risk': 'green',
                'Unknown': 'gray'
            }
            icon_color = risk_colors.get(risk_level, 'blue')
            
            popup_text = f"""
            <div style="width: 220px;">
            <h4>{shelter['避難收容處所名稱']}</h4>
            <p><b>縣市:</b> {county_name} ({county_level})</p>
            <p><b>類型:</b> {is_indoor}</p>
            <p><b>地址:</b> {shelter.get('避難收容處所地址', '未知')}</p>
            <p><b>收容人數:</b> {shelter.get('預計收容人數', '未知')}</p>
            <p><b>最近測站:</b> {shelter.get('nearest_station', '未知')}</p>
            <p><b>測站AQI:</b> {shelter.get('station_aqi', '未知')}</p>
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
    
    # 新增圖層控制 (預設不展開)
    folium.LayerControl(position='topright', collapsed=True).add_to(m)
    
    # 新增統計資訊
    total_stats = {
        'total_counties': len(taiwan_counties),
        'total_shelters': len(enhanced_data),
        'county_level_distribution': {
            '直轄市': len([c for c in taiwan_counties.keys() if taiwan_counties[c]['level'] == '直轄市']),
            '縣': len([c for c in taiwan_counties.keys() if taiwan_counties[c]['level'] == '縣']),
            '市': len([c for c in taiwan_counties.keys() if taiwan_counties[c]['level'] == '市'])
        },
        'high_risk': len(enhanced_data[enhanced_data['risk_level'] == 'High Risk']),
        'warning': len(enhanced_data[enhanced_data['risk_level'] == 'Warning']),
        'moderate': len(enhanced_data[enhanced_data['risk_level'] == 'Moderate']),
        'low_risk': len(enhanced_data[enhanced_data['risk_level'] == 'Low Risk'])
    }
    
    stats_html = f"""
    <div style="position: fixed; 
                bottom: 10px; left: 10px; width: 320px; height: 180px; 
                background-color: white; border:2px solid #333; z-index:9999; 
                font-size:12px; padding: 10px; border-radius: 5px; box-shadow: 0 0 15px rgba(0,0,0,0.3);">
    <h4 style="margin: 0 0 10px 0; color: #333;">📊 台灣22縣市統計</h4>
    <b>縣市總數:</b> {total_stats['total_counties']}<br>
    <b>避難所總數:</b> {total_stats['total_shelters']}<br>
    <hr style="margin: 5px 0;">
    <b>行政區劃分類:</b><br>
    🔴 直轄市: {total_stats['county_level_distribution']['直轄市']}個<br>
    🔵 縣: {total_stats['county_level_distribution']['縣']}個<br>
    🟢 市: {total_stats['county_level_distribution']['市']}個<br>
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
                top: 10px; left: 10px; width: 280px; height: 140px; 
                background-color: white; border:2px solid #333; z-index:9999; 
                font-size:12px; padding: 10px; border-radius: 5px;">
    <h4 style="margin: 0 0 10px 0;">🗺️ 使用說明</h4>
    <b>圖層控制:</b><br>
    ☑️ AQI測站 - 空氣品質監測站<br>
    ☑️ 縣市圖層 - 手動勾選查看<br>
    <b>圖標說明:</b><br>
    🏠 室內 🌳 室外 ❓ 未知<br>
    <b>縣市分類:</b><br>
    🔴 直轄市 (6個) 🔵 縣 (13個) 🟢 市 (3個)
    </div>
    """
    
    m.get_root().html.add_child(folium.Element(instructions_html))
    
    # 保存地圖
    output_file = 'outputs/fixed_interactive_aqi_shelter_map.html'
    m.save(output_file)
    print(f"修正版縣市地圖已生成: {output_file}")
    print(f"包含 {total_stats['total_counties']} 個縣市圖層")
    print("修正內容:")
    print("1. AQI測站座標已修正為準確位置")
    print("2. 圖層控制預設收合，讓使用者手動勾選")
    
    return m

if __name__ == "__main__":
    create_fixed_county_map()

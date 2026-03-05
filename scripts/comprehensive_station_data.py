#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
完整測站資料收集 - 環保署 + 氣象局
"""

import pandas as pd
import requests
import json
from pathlib import Path

def get_epa_aqi_stations():
    """獲取環保署空氣品質測站資料"""
    
    # 環保署開放資料API
    api_url = "https://data.moenv.gov.tw/api/v2/aqx_p_432?limit=1000"
    
    try:
        response = requests.get(api_url, timeout=30)
        response.raise_for_status()
        
        data = response.json()
        if 'records' in data:
            stations = []
            for record in data['records']:
                station = {
                    'SiteName': record.get('SiteName', ''),
                    'County': record.get('County', ''),
                    'AQI': record.get('AQI', 0),
                    'Longitude': float(record.get('Longitude', 0)),
                    'Latitude': float(record.get('Latitude', 0)),
                    'SiteType': record.get('SiteType', ''),
                    'Address': record.get('Address', '')
                }
                stations.append(station)
            
            print(f"成功獲取 {len(stations)} 個環保署測站資料")
            return pd.DataFrame(stations)
        else:
            print("API回應格式錯誤")
            return None
            
    except Exception as e:
        print(f"獲取環保署資料失敗: {e}")
        return None

def get_cwb_weather_stations():
    """獲取氣象局測站資料"""
    
    # 氣象局開放資料API
    api_url = "https://opendata.cwa.gov.tw/api/v1/rest/datastore/O-A0001-001?Authorization=CWA-1EFE6E8A-8E88-4E2C-9F1E-836B7F7C6E6D&limit=1000"
    
    try:
        response = requests.get(api_url, timeout=30)
        response.raise_for_status()
        
        data = response.json()
        if 'success' in data and data['success'] == 'true':
            stations = []
            for record in data['records']['Station']:
                station = {
                    'StationName': record.get('StationName', ''),
                    'StationID': record.get('StationID', ''),
                    'County': record.get('CountyName', ''),
                    'Township': record.get('TownshipName', ''),
                    'Longitude': float(record.get('Lon', 0)),
                    'Latitude': float(record.get('Lat', 0)),
                    'Altitude': float(record.get('Altitude', 0)),
                    'StationType': '氣象站'
                }
                stations.append(station)
            
            print(f"成功獲取 {len(stations)} 個氣象局測站資料")
            return pd.DataFrame(stations)
        else:
            print("氣象局API回應格式錯誤")
            return None
            
    except Exception as e:
        print(f"獲取氣象局資料失敗: {e}")
        return None

def create_comprehensive_station_data():
    """創建完整測站資料"""
    
    print("開始收集完整測站資料...")
    
    # 獲取環保署測站
    epa_stations = get_epa_aqi_stations()
    
    # 獲取氣象局測站
    cwb_stations = get_cwb_weather_stations()
    
    all_stations = []
    
    # 處理環保署測站
    if epa_stations is not None:
        for _, station in epa_stations.iterrows():
            all_stations.append({
                'Source': '環保署',
                'StationName': station['SiteName'],
                'StationType': '空氣品質測站',
                'County': station['County'],
                'Longitude': station['Longitude'],
                'Latitude': station['Latitude'],
                'AQI': station['AQI'],
                'Address': station['Address']
            })
    
    # 處理氣象局測站
    if cwb_stations is not None:
        for _, station in cwb_stations.iterrows():
            all_stations.append({
                'Source': '氣象局',
                'StationName': station['StationName'],
                'StationType': '氣象測站',
                'County': station['County'],
                'Township': station['Township'],
                'Longitude': station['Longitude'],
                'Latitude': station['Latitude'],
                'Altitude': station['Altitude'],
                'StationID': station['StationID']
            })
    
    # 轉換為DataFrame
    stations_df = pd.DataFrame(all_stations)
    
    # 保存完整資料
    output_file = 'outputs/comprehensive_stations.csv'
    stations_df.to_csv(output_file, index=False, encoding='utf-8-sig')
    print(f"完整測站資料已保存至: {output_file}")
    
    # 統計資訊
    print("\n測站統計:")
    print(f"總測站數: {len(stations_df)}")
    print(f"環保署測站: {len(stations_df[stations_df['Source'] == '環保署'])}")
    print(f"氣象局測站: {len(stations_df[stations_df['Source'] == '氣象局'])}")
    
    # 按縣市統計
    county_stats = stations_df.groupby(['Source', 'County']).size().reset_index(name='Count')
    print("\n按縣市分佈:")
    print(county_stats.head(20))
    
    return stations_df

def create_fixed_shelter_map():
    """創建修正版避難所地圖"""
    
    # 載入完整測站資料
    stations_df = create_comprehensive_station_data()
    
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
    
    print(f"\n避難所資料清理:")
    print(f"原始記錄: {len(shelter_data)}")
    print(f"有效記錄: {len(clean_shelter_data)}")
    print(f"移除記錄: {len(shelter_data) - len(clean_shelter_data)}")
    
    # 合併風險資料
    enhanced_data = clean_shelter_data.merge(
        risk_data, 
        left_on='避難收容處所名稱', 
        right_on='shelter_name', 
        how='left'
    )
    
    # 台灣22個縣市定義
    taiwan_counties = {
        '臺北市': {'level': '直轄市', 'center': [25.03, 121.56]},
        '新北市': {'level': '直轄市', 'center': [25.02, 121.54]},
        '桃園市': {'level': '直轄市', 'center': [24.99, 121.30]},
        '臺中市': {'level': '直轄市', 'center': [24.14, 120.67]},
        '臺南市': {'level': '直轄市', 'center': [22.98, 120.20]},
        '高雄市': {'level': '直轄市', 'center': [22.63, 120.31]},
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
        '基隆市': {'level': '市', 'center': [25.13, 121.74]},
        '新竹市': {'level': '市', 'center': [24.80, 120.97]},
        '嘉義市': {'level': '市', 'center': [23.48, 120.45]}
    }
    
    # 創建地圖
    import folium
    
    m = folium.Map(
        location=[23.8, 120.9],
        zoom_start=7,
        tiles='OpenStreetMap',
        control_scale=True,
        prefer_canvas=True
    )
    
    # 圖層 A: 完整測站資料
    station_group = folium.FeatureGroup(name="完整測站資料")
    
    # 只顯示環保署測站（有AQI資料）
    epa_stations = stations_df[stations_df['Source'] == '環保署']
    
    for _, station in epa_stations.iterrows():
        aqi = station.get('AQI', 0)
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
            popup=f"<b>{station['StationName']}</b><br>來源: {station['Source']}<br>縣市: {station['County']}<br>AQI: {aqi}<br>狀態: {'良好' if aqi <= 50 else '普通' if aqi <= 100 else '不健康'}",
            color='black',
            weight=1,
            fillColor=color,
            fillOpacity=0.7,
            tooltip=f"{station['StationName']} (AQI: {aqi})"
        ).add_to(station_group)
    
    station_group.add_to(m)
    
    # 圖層 B: 修正後的避難所
    shelter_group = folium.FeatureGroup(name="修正後避難所")
    
    # 縣市名稱映射
    def map_to_county(township_name):
        if pd.isna(township_name):
            return None
        
        township_name = str(township_name)
        
        for county in taiwan_counties.keys():
            if county in township_name:
                return county
        
        # 簡化映射邏輯
        mapping_rules = {
            '臺北市': '臺北市', '台北市': '臺北市',
            '新北市': '新北市',
            '桃園市': '桃園市',
            '臺中市': '臺中市', '台中市': '臺中市',
            '臺南市': '臺南市', '台南市': '臺南市',
            '高雄市': '高雄市',
            '宜蘭縣': '宜蘭縣',
            '新竹縣': '新竹縣',
            '苗栗縣': '苗栗縣',
            '彰化縣': '彰化縣',
            '南投縣': '南投縣',
            '雲林縣': '雲林縣',
            '嘉義縣': '嘉義縣',
            '屏東縣': '屏東縣',
            '花蓮縣': '花蓮縣',
            '臺東縣': '臺東縣', '台東縣': '臺東縣',
            '澎湖縣': '澎湖縣',
            '金門縣': '金門縣',
            '連江縣': '連江縣',
            '基隆市': '基隆市',
            '新竹市': '新竹市',
            '嘉義市': '嘉義市'
        }
        
        for pattern, county in mapping_rules.items():
            if pattern in township_name:
                return county
        
        return None
    
    enhanced_data['縣市'] = enhanced_data['縣市及鄉鎮市區'].apply(map_to_county)
    enhanced_data = enhanced_data.dropna(subset=['縣市'])
    
    # 為每個縣市創建圖層
    for county_name, county_info in taiwan_counties.items():
        county_shelters = enhanced_data[enhanced_data['縣市'] == county_name]
        
        if len(county_shelters) == 0:
            continue
        
        county_level = county_info['level']
        county_color = 'red' if county_level == '直轄市' else 'blue' if county_level == '縣' else 'green'
        
        county_group = folium.FeatureGroup(
            name=f"{county_name} ({county_level}) - {len(county_shelters)}個"
        )
        
        for _, shelter in county_shelters.iterrows():
            if pd.isna(shelter['緯度']) or pd.isna(shelter['經度']):
                continue
            
            is_indoor = shelter.get('is_indoor', 'unknown')
            risk_level = shelter.get('risk_level', 'Unknown')
            
            if is_indoor == 'indoor':
                icon_name = 'home'
            elif is_indoor == 'outdoor':
                icon_name = 'tree'
            else:
                icon_name = 'question-sign'
            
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
            <p><b>座標:</b> ({shelter['經度']:.6f}, {shelter['緯度']:.6f})</p>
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
    folium.LayerControl(position='topright', collapsed=True).add_to(m)
    
    # 新增統計資訊
    stats_html = f"""
    <div style="position: fixed; 
                bottom: 10px; left: 10px; width: 320px; height: 200px; 
                background-color: white; border:2px solid #333; z-index:9999; 
                font-size:12px; padding: 10px; border-radius: 5px; box-shadow: 0 0 15px rgba(0,0,0,0.3);">
    <h4 style="margin: 0 0 10px 0; color: #333;">📊 完整測站統計</h4>
    <b>環保署測站:</b> {len(epa_stations)}個<br>
    <b>氣象局測站:</b> {len(stations_df[stations_df['Source'] == '氣象局'])}個<br>
    <b>總測站數:</b> {len(stations_df)}個<br>
    <hr style="margin: 5px 0;">
    <b>避難所統計:</b><br>
    原始記錄: {len(shelter_data)}個<br>
    有效記錄: {len(clean_shelter_data)}個<br>
    移除記錄: {len(shelter_data) - len(clean_shelter_data)}個<br>
    <hr style="margin: 5px 0;">
    <b>座標問題:</b><br>
    經度範圍: {clean_shelter_data['經度'].min():.3f} ~ {clean_shelter_data['經度'].max():.3f}<br>
    緯度範圍: {clean_shelter_data['緯度'].min():.3f} ~ {clean_shelter_data['緯度'].max():.3f}
    </div>
    """
    
    m.get_root().html.add_child(folium.Element(stats_html))
    
    # 保存地圖
    output_file = 'outputs/fixed_comprehensive_map.html'
    m.save(output_file)
    print(f"\n修正版完整地圖已生成: {output_file}")
    
    return m

if __name__ == "__main__":
    create_fixed_shelter_map()

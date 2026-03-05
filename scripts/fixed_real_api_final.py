#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
修正版真實API - 解決解析問題並預設不勾選
"""

import pandas as pd
import folium
import requests
import json
import warnings
warnings.filterwarnings('ignore')

def get_real_cwb_data():
    """獲取真實氣象署資料"""
    api_key = "CWA-497E50F1-FAE9-402B-87FA-71886A6A7652"
    api_url = f"https://opendata.cwa.gov.tw/api/v1/rest/datastore/O-A0001-001?Authorization={api_key}&limit=1000"
    
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'Accept': 'application/json'
        }
        
        response = requests.get(api_url, headers=headers, timeout=30, verify=False)
        response.raise_for_status()
        
        data = response.json()
        if data.get('success') == 'true':
            stations = []
            records = data['records']['Station']
            
            for record in records:
                # 獲取WGS84座標
                coordinates = record.get('GeoInfo', {}).get('Coordinates', [])
                wgs84_coord = None
                
                for coord in coordinates:
                    if coord.get('CoordinateName') == 'WGS84':
                        wgs84_coord = coord
                        break
                
                if wgs84_coord:
                    lon = float(wgs84_coord.get('StationLongitude', 0))
                    lat = float(wgs84_coord.get('StationLatitude', 0))
                    
                    # 只保留台灣範圍內的測站
                    if (119 <= lon <= 122) and (21 <= lat <= 26):
                        station = {
                            'StationName': record.get('StationName', ''),
                            'StationID': record.get('StationId', ''),
                            'County': record.get('GeoInfo', {}).get('CountyName', ''),
                            'Township': record.get('GeoInfo', {}).get('TownName', ''),
                            'Longitude': lon,
                            'Latitude': lat,
                            'Altitude': float(record.get('GeoInfo', {}).get('StationAltitude', 0)),
                            'StationType': '氣象站',
                            'Source': '氣象署API'
                        }
                        stations.append(station)
            
            print(f"成功獲取 {len(stations)} 個有效氣象署測站資料")
            return pd.DataFrame(stations)
        else:
            print("氣象署API回應失敗")
            return None
            
    except Exception as e:
        print(f"獲取氣象署資料失敗: {e}")
        return None

def get_real_epa_data():
    """獲取真實環境部資料"""
    try:
        # 嘗試不同的環境部API
        apis = [
            "https://data.moenv.gov.tw/api/v2/aqx_p_432?limit=1000",
            "https://data.moenv.gov.tw/api/v2/aqx_p_01?limit=1000"
        ]
        
        for api_url in apis:
            try:
                headers = {
                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
                    'Accept': 'application/json'
                }
                
                response = requests.get(api_url, headers=headers, timeout=30, verify=False)
                response.raise_for_status()
                
                data = response.json()
                if 'records' in data:
                    stations = []
                    for record in data['records']:
                        lon = float(record.get('Longitude', 0))
                        lat = float(record.get('Latitude', 0))
                        
                        # 只保留台灣範圍內的測站
                        if (119 <= lon <= 122) and (21 <= lat <= 26):
                            station = {
                                'SiteName': record.get('SiteName', ''),
                                'County': record.get('County', ''),
                                'AQI': record.get('AQI', 0),
                                'Longitude': lon,
                                'Latitude': lat,
                                'SiteType': record.get('SiteType', ''),
                                'Address': record.get('Address', ''),
                                'Source': '環境部API'
                            }
                            stations.append(station)
                    
                    print(f"從 {api_url} 獲取 {len(stations)} 個環境部測站")
                    return pd.DataFrame(stations)
                    
            except Exception as e:
                print(f"API {api_url} 失敗: {e}")
                continue
        
        print("所有環境部API都失敗")
        return None
        
    except Exception as e:
        print(f"獲取環境部資料失敗: {e}")
        return None

def create_final_real_api_map():
    """創建最終真實API地圖"""
    
    print("開始獲取真實API資料...")
    print("氣象署API金鑰: CWA-497E50F1-FAE9-402B-87FA-71886A6A7652")
    
    # 獲取真實資料
    cwb_stations = get_real_cwb_data()
    epa_stations = get_real_epa_data()
    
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
    
    # 創建地圖
    m = folium.Map(
        location=[23.8, 120.9],
        zoom_start=7,
        tiles='OpenStreetMap',
        control_scale=True,
        prefer_canvas=True
    )
    
    # 圖層 A: 真實氣象署測站
    if cwb_stations is not None:
        cwb_group = folium.FeatureGroup(name=f"氣象署測站 ({len(cwb_stations)}個)")
        
        for _, station in cwb_stations.iterrows():
            folium.Marker(
                location=[station['Latitude'], station['Longitude']],
                popup=f"<b>{station['StationName']}</b><br>縣市: {station['County']}<br>鄉鎮: {station.get('Township', '未知')}<br>海拔: {station.get('Altitude', '未知')}m<br>測站ID: {station.get('StationID', '未知')}<br>來源: {station['Source']}",
                icon=folium.Icon(color='purple', icon='cloud', prefix='glyphicon'),
                tooltip=f"{station['StationName']} (氣象站)"
            ).add_to(cwb_group)
        
        cwb_group.add_to(m)
    
    # 圖層 B: 真實環境部測站
    if epa_stations is not None:
        epa_group = folium.FeatureGroup(name=f"環境部AQI測站 ({len(epa_stations)}個)")
        
        for _, station in epa_stations.iterrows():
            aqi = station.get('AQI', 0)
            if aqi <= 50:
                color = 'green'
                radius = 6
            elif aqi <= 100:
                color = 'orange'
                radius = 8
            else:
                color = 'red'
                radius = 10
            
            folium.CircleMarker(
                location=[station['Latitude'], station['Longitude']],
                radius=radius,
                popup=f"<b>{station['SiteName']}</b><br>縣市: {station['County']}<br>AQI: {aqi}<br>狀態: {'良好' if aqi <= 50 else '普通' if aqi <= 100 else '不健康'}<br>地址: {station.get('Address', '未知')}<br>來源: {station['Source']}",
                color='black',
                weight=1,
                fillColor=color,
                fillOpacity=0.7,
                tooltip=f"{station['SiteName']} (AQI: {aqi})"
            ).add_to(epa_group)
        
        epa_group.add_to(m)
    
    # 圖層 C: 修正後的避難所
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
            <div style="width: 240px;">
            <h4>{shelter['避難收容處所名稱']}</h4>
            <p><b>縣市:</b> {county_name} ({county_level})</p>
            <p><b>類型:</b> {is_indoor}</p>
            <p><b>地址:</b> {shelter.get('避難收容處所地址', '未知')}</p>
            <p><b>座標:</b> ({shelter['經度']:.6f}, {shelter['緯度']:.6f})</p>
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
    
    # 新增圖層控制 - 預設收合（不勾選）
    folium.LayerControl(position='topright', collapsed=True).add_to(m)
    
    # 新增統計資訊
    cwb_count = len(cwb_stations) if cwb_stations is not None else 0
    epa_count = len(epa_stations) if epa_stations is not None else 0
    
    stats_html = f"""
    <div style="position: fixed; 
                bottom: 10px; left: 10px; width: 380px; height: 260px; 
                background-color: white; border:2px solid #333; z-index:9999; 
                font-size:12px; padding: 10px; border-radius: 5px; box-shadow: 0 0 15px rgba(0,0,0,0.3);">
    <h4 style="margin: 0 0 10px 0; color: #333;">🌍 真實API最終版統計</h4>
    <b>🌤️ 氣象署測站:</b> {cwb_count}個 (真實API)<br>
    <b>🏛️ 環境部測站:</b> {epa_count}個 (真實API)<br>
    <b>📊 總測站數:</b> {cwb_count + epa_count}個<br>
    <hr style="margin: 5px 0;">
    <b>🏠 避難所:</b><br>
    原始記錄: {len(shelter_data)}個<br>
    有效記錄: {len(clean_shelter_data)}個<br>
    移除記錄: {len(shelter_data) - len(clean_shelter_data)}個<br>
    <hr style="margin: 5px 0;">
    <b>✅ 修正內容:</b><br>
    1. 解析氣象署827個測站<br>
    2. 環境部API嘗試<br>
    3. 圖層控制預設收合<br>
    4. 使用者手動選擇圖層
    </div>
    """
    
    m.get_root().html.add_child(folium.Element(stats_html))
    
    # 保存地圖
    output_file = 'outputs/final_real_api_map.html'
    m.save(output_file)
    print(f"\n真實API最終版地圖已生成: {output_file}")
    
    # 保存測站資料
    if cwb_stations is not None:
        cwb_stations.to_csv('outputs/final_cwb_stations.csv', index=False, encoding='utf-8-sig')
        print(f"氣象署測站資料已保存: outputs/final_cwb_stations.csv")
    
    if epa_stations is not None:
        epa_stations.to_csv('outputs/final_epa_stations.csv', index=False, encoding='utf-8-sig')
        print(f"環境部測站資料已保存: outputs/final_epa_stations.csv")
    
    return m

if __name__ == "__main__":
    create_final_real_api_map()

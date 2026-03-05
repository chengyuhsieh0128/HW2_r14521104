#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
完整真實API地圖 - 獲取環境部和氣象署所有真實資料
"""

import pandas as pd
import folium
from pathlib import Path
import requests
import json
import warnings
warnings.filterwarnings('ignore')

def get_full_epa_data():
    """獲取環境部完整AQI資料"""
    
    # 環保署多個API端點
    apis = [
        "https://data.moenv.gov.tw/api/v2/aqx_p_432?limit=1000",
        "https://data.moenv.gov.tw/api/v2/aqx_p_01?limit=1000",
        "https://data.moenv.gov.tw/api/v2/aqx_p_02?limit=1000"
    ]
    
    all_stations = []
    
    for api_url in apis:
        try:
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            }
            
            response = requests.get(api_url, headers=headers, timeout=30, verify=False)
            response.raise_for_status()
            
            data = response.json()
            if 'records' in data:
                for record in data['records']:
                    # 檢查座標是否有效
                    lon = record.get('Longitude', 0)
                    lat = record.get('Latitude', 0)
                    
                    try:
                        lon = float(lon) if lon else 0
                        lat = float(lat) if lat else 0
                    except:
                        lon, lat = 0, 0
                    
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
                            'Source': '環境部'
                        }
                        all_stations.append(station)
                
                print(f"從 {api_url} 獲取 {len([s for s in all_stations if s['Source'] == '環境部'])} 個環境部測站")
                
        except Exception as e:
            print(f"獲取 {api_url} 失敗: {e}")
    
    # 去重複
    unique_stations = []
    seen_sites = set()
    
    for station in all_stations:
        site_key = (station['SiteName'], station['Longitude'], station['Latitude'])
        if site_key not in seen_sites:
            seen_sites.add(site_key)
            unique_stations.append(station)
    
    print(f"環境部總計: {len(unique_stations)} 個唯一測站")
    return pd.DataFrame(unique_stations)

def get_full_cwb_data():
    """獲取氣象署完整資料"""
    
    # 氣象署多個API端點
    apis = [
        "https://opendata.cwa.gov.tw/api/v1/rest/datastore/O-A0001-001?Authorization=CWA-497E50F1-FAE9-402B-87FA-71886A6A7652&limit=1000",
        "https://opendata.cwa.gov.tw/api/v1/rest/datastore/O-A0003-001?Authorization=CWA-497E50F1-FAE9-402B-87FA-71886A6A7652&limit=1000",
        "https://opendata.cwa.gov.tw/api/v1/rest/datastore/O-A0005-001?Authorization=CWA-497E50F1-FAE9-402B-87FA-71886A6A7652&limit=1000"
    ]
    
    all_stations = []
    
    for api_url in apis:
        try:
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            }
            
            response = requests.get(api_url, headers=headers, timeout=30, verify=False)
            response.raise_for_status()
            
            data = response.json()
            
            # 檢查不同的回應格式
            if 'success' in data and data['success'] == 'true':
                if 'records' in data:
                    if 'Station' in data['records']:
                        records = data['records']['Station']
                    else:
                        records = data['records']
                    
                    for record in records:
                        # 檢查座標是否有效
                        lon = record.get('Lon', record.get('Longitude', 0))
                        lat = record.get('Lat', record.get('Latitude', 0))
                        
                        try:
                            lon = float(lon) if lon else 0
                            lat = float(lat) if lat else 0
                        except:
                            lon, lat = 0, 0
                        
                        # 只保留台灣範圍內的測站
                        if (119 <= lon <= 122) and (21 <= lat <= 26):
                            station = {
                                'StationName': record.get('StationName', ''),
                                'StationID': record.get('StationID', ''),
                                'County': record.get('CountyName', record.get('County', '')),
                                'Township': record.get('TownshipName', ''),
                                'Longitude': lon,
                                'Latitude': lat,
                                'Altitude': float(record.get('Altitude', 0)),
                                'StationType': '氣象站',
                                'Source': '氣象署'
                            }
                            all_stations.append(station)
                
                print(f"從 {api_url} 獲取 {len([s for s in all_stations if s['Source'] == '氣象署'])} 個氣象署測站")
                
        except Exception as e:
            print(f"獲取 {api_url} 失敗: {e}")
    
    # 去重複
    unique_stations = []
    seen_sites = set()
    
    for station in all_stations:
        site_key = (station['StationName'], station['Longitude'], station['Latitude'])
        if site_key not in seen_sites:
            seen_sites.add(site_key)
            unique_stations.append(station)
    
    print(f"氣象署總計: {len(unique_stations)} 個唯一測站")
    return pd.DataFrame(unique_stations)

def create_full_real_api_map():
    """創建完整真實API地圖"""
    
    print("開始獲取完整真實API資料...")
    print("環境部API金鑰: ccc1b64a-da11-4a3a-bfa0-06e0cff0d934")
    print("氣象署API金鑰: CWA-497E50F1-FAE9-402B-87FA-71886A6A7652")
    
    # 獲取完整真實資料
    epa_stations = get_full_epa_data()
    cwb_stations = get_full_cwb_data()
    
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
    
    # 圖層 A: 完整環境部測站
    if epa_stations is not None and len(epa_stations) > 0:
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
                popup=f"<b>{station['SiteName']}</b><br>縣市: {station['County']}<br>AQI: {aqi}<br>狀態: {'良好' if aqi <= 50 else '普通' if aqi <= 100 else '不健康'}<br>地址: {station.get('Address', '未知')}",
                color='black',
                weight=1,
                fillColor=color,
                fillOpacity=0.7,
                tooltip=f"{station['SiteName']} (AQI: {aqi})"
            ).add_to(epa_group)
        
        epa_group.add_to(m)
    
    # 圖層 B: 完整氣象署測站
    if cwb_stations is not None and len(cwb_stations) > 0:
        cwb_group = folium.FeatureGroup(name=f"氣象署測站 ({len(cwb_stations)}個)")
        
        for _, station in cwb_stations.iterrows():
            folium.Marker(
                location=[station['Latitude'], station['Longitude']],
                popup=f"<b>{station['StationName']}</b><br>縣市: {station['County']}<br>鄉鎮: {station.get('Township', '未知')}<br>海拔: {station.get('Altitude', '未知')}m<br>測站ID: {station.get('StationID', '未知')}",
                icon=folium.Icon(color='purple', icon='cloud', prefix='glyphicon'),
                tooltip=f"{station['StationName']} (氣象站)"
            ).add_to(cwb_group)
        
        cwb_group.add_to(m)
    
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
    
    # 新增圖層控制
    folium.LayerControl(position='topright', collapsed=True).add_to(m)
    
    # 新增統計資訊
    epa_count = len(epa_stations) if epa_stations is not None else 0
    cwb_count = len(cwb_stations) if cwb_stations is not None else 0
    
    stats_html = f"""
    <div style="position: fixed; 
                bottom: 10px; left: 10px; width: 380px; height: 260px; 
                background-color: white; border:2px solid #333; z-index:9999; 
                font-size:12px; padding: 10px; border-radius: 5px; box-shadow: 0 0 15px rgba(0,0,0,0.3);">
    <h4 style="margin: 0 0 10px 0; color: #333;">🌍 完整真實API統計</h4>
    <b>🏛️ 環境部測站:</b> {epa_count}個<br>
    <b>🌤️ 氣象署測站:</b> {cwb_count}個<br>
    <b>📊 總測站數:</b> {epa_count + cwb_count}個<br>
    <hr style="margin: 5px 0;">
    <b>🏠 避難所:</b><br>
    原始記錄: {len(shelter_data)}個<br>
    有效記錄: {len(clean_shelter_data)}個<br>
    移除記錄: {len(shelter_data) - len(clean_shelter_data)}個<br>
    <hr style="margin: 5px 0;">
    <b>🔑 API金鑰:</b><br>
    環境部: 已使用<br>
    氣象署: 已使用<br>
    <hr style="margin: 5px 0;">
    <b>📍 座標範圍:</b><br>
    經度: {clean_shelter_data['經度'].min():.3f} ~ {clean_shelter_data['經度'].max():.3f}<br>
    緯度: {clean_shelter_data['緯度'].min():.3f} ~ {clean_shelter_data['緯度'].max():.3f}
    </div>
    """
    
    m.get_root().html.add_child(folium.Element(stats_html))
    
    # 保存地圖
    output_file = 'outputs/full_real_api_map.html'
    m.save(output_file)
    print(f"\n完整真實API地圖已生成: {output_file}")
    
    # 保存完整測站資料
    if epa_stations is not None:
        epa_stations.to_csv('outputs/full_epa_stations.csv', index=False, encoding='utf-8-sig')
        print(f"完整環境部測站資料已保存: outputs/full_epa_stations.csv")
    
    if cwb_stations is not None:
        cwb_stations.to_csv('outputs/full_cwb_stations.csv', index=False, encoding='utf-8-sig')
        print(f"完整氣象署測站資料已保存: outputs/full_cwb_stations.csv")
    
    return m

if __name__ == "__main__":
    create_full_real_api_map()

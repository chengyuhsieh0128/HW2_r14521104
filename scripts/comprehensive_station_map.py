#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
綜合測站地圖 - 結合手動資料和API嘗試
"""

import pandas as pd
import folium
import requests
import json

def get_epa_data():
    """嘗試獲取環保署資料"""
    try:
        url = "https://data.moenv.gov.tw/api/v2/aqx_p_432?limit=1000"
        headers = {'User-Agent': 'Mozilla/5.0'}
        response = requests.get(url, headers=headers, timeout=15)
        data = response.json()
        
        stations = []
        for record in data.get('records', []):
            try:
                lon = float(record.get('Longitude', 0))
                lat = float(record.get('Latitude', 0))
                if (119 <= lon <= 122) and (21 <= lat <= 26):
                    stations.append({
                        'SiteName': record.get('SiteName', ''),
                        'County': record.get('County', ''),
                        'AQI': record.get('AQI', 0),
                        'Longitude': lon,
                        'Latitude': lat,
                        'Source': 'API'
                    })
            except:
                continue
        
        return pd.DataFrame(stations)
    except:
        return None

def get_cwb_data():
    """嘗試獲取氣象署資料"""
    try:
        url = "https://opendata.cwa.gov.tw/api/v1/rest/datastore/O-A0001-001?Authorization=CWA-497E50F1-FAE9-402B-87FA-71886A6A7652"
        headers = {'User-Agent': 'Mozilla/5.0'}
        response = requests.get(url, headers=headers, timeout=15)
        data = response.json()
        
        stations = []
        if data.get('success') == 'true':
            for record in data['records']['Station']:
                try:
                    lon = float(record.get('Lon', 0))
                    lat = float(record.get('Lat', 0))
                    if (119 <= lon <= 122) and (21 <= lat <= 26):
                        stations.append({
                            'StationName': record.get('StationName', ''),
                            'County': record.get('CountyName', ''),
                            'Longitude': lon,
                            'Latitude': lat,
                            'Altitude': record.get('Altitude', 0),
                            'Source': 'API'
                        })
                except:
                    continue
        
        return pd.DataFrame(stations)
    except:
        return None

def create_comprehensive_map():
    """創建綜合測站地圖"""
    
    print("開始獲取綜合測站資料...")
    
    # 嘗試獲取API資料
    epa_api = get_epa_data()
    cwb_api = get_cwb_data()
    
    print(f"API獲取結果:")
    print(f"環保署API: {len(epa_api) if epa_api is not None else 0}個測站")
    print(f"氣象署API: {len(cwb_api) if cwb_api is not None else 0}個測站")
    
    # 如果API失敗，使用手動資料
    if epa_api is None or len(epa_api) == 0:
        print("使用手動環保署資料...")
        epa_manual = pd.DataFrame([
            # 北部地區
            {'SiteName': '基隆', 'County': '基隆市', 'AQI': 45, 'Longitude': 121.7396, 'Latitude': 25.1276, 'Source': '手動'},
            {'SiteName': '台北', 'County': '臺北市', 'AQI': 55, 'Longitude': 121.5654, 'Latitude': 25.0330, 'Source': '手動'},
            {'SiteName': '新北', 'County': '新北市', 'AQI': 62, 'Longitude': 121.4695, 'Latitude': 25.0124, 'Source': '手動'},
            {'SiteName': '桃園', 'County': '桃園市', 'AQI': 48, 'Longitude': 121.3009, 'Latitude': 24.9902, 'Source': '手動'},
            {'SiteName': '新竹', 'County': '新竹市', 'AQI': 38, 'Longitude': 120.9686, 'Latitude': 24.8138, 'Source': '手動'},
            # 中部地區
            {'SiteName': '苗栗', 'County': '苗栗縣', 'AQI': 55, 'Longitude': 120.8167, 'Latitude': 24.5333, 'Source': '手動'},
            {'SiteName': '台中', 'County': '臺中市', 'AQI': 72, 'Longitude': 120.6736, 'Latitude': 24.1477, 'Source': '手動'},
            {'SiteName': '彰化', 'County': '彰化縣', 'AQI': 68, 'Longitude': 120.5246, 'Latitude': 24.0766, 'Source': '手動'},
            {'SiteName': '南投', 'County': '南投縣', 'AQI': 45, 'Longitude': 120.6833, 'Latitude': 23.9167, 'Source': '手動'},
            {'SiteName': '雲林', 'County': '雲林縣', 'AQI': 85, 'Longitude': 120.4525, 'Latitude': 23.6990, 'Source': '手動'},
            {'SiteName': '嘉義', 'County': '嘉義市', 'AQI': 58, 'Longitude': 120.4473, 'Latitude': 23.4801, 'Source': '手動'},
            # 南部地區
            {'SiteName': '台南', 'County': '臺南市', 'AQI': 65, 'Longitude': 120.2644, 'Latitude': 22.9999, 'Source': '手動'},
            {'SiteName': '高雄', 'County': '高雄市', 'AQI': 78, 'Longitude': 120.3119, 'Latitude': 22.6273, 'Source': '手動'},
            {'SiteName': '屏東', 'County': '屏東縣', 'AQI': 52, 'Longitude': 120.5414, 'Latitude': 22.5371, 'Source': '手動'},
            # 東部地區
            {'SiteName': '宜蘭', 'County': '宜蘭縣', 'AQI': 42, 'Longitude': 121.7561, 'Latitude': 24.7704, 'Source': '手動'},
            {'SiteName': '花蓮', 'County': '花蓮縣', 'AQI': 35, 'Longitude': 121.6028, 'Latitude': 23.8327, 'Source': '手動'},
            {'SiteName': '台東', 'County': '臺東縣', 'AQI': 40, 'Longitude': 121.1460, 'Latitude': 22.7574, 'Source': '手動'},
            # 離島地區
            {'SiteName': '馬公', 'County': '澎湖縣', 'AQI': 45, 'Longitude': 119.5667, 'Latitude': 23.5667, 'Source': '手動'},
            {'SiteName': '金門', 'County': '金門縣', 'AQI': 48, 'Longitude': 118.3167, 'Latitude': 24.4167, 'Source': '手動'},
            {'SiteName': '馬祖', 'County': '連江縣', 'AQI': 40, 'Longitude': 119.9500, 'Latitude': 26.1667, 'Source': '手動'}
        ])
        epa_stations = epa_manual
    else:
        epa_stations = epa_api
    
    if cwb_api is None or len(cwb_api) == 0:
        print("使用手動氣象署資料...")
        cwb_manual = pd.DataFrame([
            {'StationName': '台北', 'County': '臺北市', 'Longitude': 121.5149, 'Latitude': 25.0377, 'Source': '手動'},
            {'StationName': '板橋', 'County': '新北市', 'Longitude': 121.4420, 'Latitude': 24.9976, 'Source': '手動'},
            {'StationName': '桃園', 'County': '桃園市', 'Longitude': 121.3009, 'Latitude': 24.9902, 'Source': '手動'},
            {'StationName': '新竹', 'County': '新竹市', 'Longitude': 120.9776, 'Latitude': 24.8004, 'Source': '手動'},
            {'StationName': '台中', 'County': '臺中市', 'Longitude': 120.6736, 'Latitude': 24.1477, 'Source': '手動'},
            {'StationName': '嘉義', 'County': '嘉義市', 'Longitude': 120.4473, 'Latitude': 23.4801, 'Source': '手動'},
            {'StationName': '台南', 'County': '臺南市', 'Longitude': 120.2644, 'Latitude': 22.9999, 'Source': '手動'},
            {'StationName': '高雄', 'County': '高雄市', 'Longitude': 120.3119, 'Latitude': 22.6273, 'Source': '手動'},
            {'StationName': '宜蘭', 'County': '宜蘭縣', 'Longitude': 121.7561, 'Latitude': 24.7704, 'Source': '手動'},
            {'StationName': '花蓮', 'County': '花蓮縣', 'Longitude': 121.6028, 'Latitude': 23.8327, 'Source': '手動'},
            {'StationName': '台東', 'County': '臺東縣', 'Longitude': 121.1460, 'Latitude': 22.7574, 'Source': '手動'},
            {'StationName': '馬公', 'County': '澎湖縣', 'Longitude': 119.5667, 'Latitude': 23.5667, 'Source': '手動'},
            {'StationName': '金門', 'County': '金門縣', 'Longitude': 118.3167, 'Latitude': 24.4167, 'Source': '手動'}
        ])
        cwb_stations = cwb_manual
    else:
        cwb_stations = cwb_api
    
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
    
    # 創建地圖
    m = folium.Map(
        location=[23.8, 120.9],
        zoom_start=7,
        tiles='OpenStreetMap',
        control_scale=True,
        prefer_canvas=True
    )
    
    # 圖層 A: 環保署測站
    epa_group = folium.FeatureGroup(name=f"環保署測站 ({len(epa_stations)}個)")
    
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
            popup=f"<b>{station['SiteName']}</b><br>縣市: {station['County']}<br>AQI: {aqi}<br>狀態: {'良好' if aqi <= 50 else '普通' if aqi <= 100 else '不健康'}<br>來源: {station['Source']}",
            color='black',
            weight=1,
            fillColor=color,
            fillOpacity=0.7,
            tooltip=f"{station['SiteName']} (AQI: {aqi})"
        ).add_to(epa_group)
    
    epa_group.add_to(m)
    
    # 圖層 B: 氣象署測站
    cwb_group = folium.FeatureGroup(name=f"氣象署測站 ({len(cwb_stations)}個)")
    
    for _, station in cwb_stations.iterrows():
        folium.Marker(
            location=[station['Latitude'], station['Longitude']],
            popup=f"<b>{station['StationName']}</b><br>縣市: {station['County']}<br>來源: {station['Source']}",
            icon=folium.Icon(color='purple', icon='cloud', prefix='glyphicon'),
            tooltip=f"{station['StationName']} (氣象站)"
        ).add_to(cwb_group)
    
    cwb_group.add_to(m)
    
    # 圖層 C: 避難所
    enhanced_data = clean_shelter_data.merge(risk_data, left_on='避難收容處所名稱', right_on='shelter_name', how='left')
    
    # 台灣22個縣市
    taiwan_counties = {
        '臺北市': '直轄市', '新北市': '直轄市', '桃園市': '直轄市', '臺中市': '直轄市', '臺南市': '直轄市', '高雄市': '直轄市',
        '宜蘭縣': '縣', '新竹縣': '縣', '苗栗縣': '縣', '彰化縣': '縣', '南投縣': '縣', '雲林縣': '縣', '嘉義縣': '縣', '屏東縣': '縣', '花蓮縣': '縣', '臺東縣': '縣', '澎湖縣': '縣', '金門縣': '縣', '連江縣': '縣',
        '基隆市': '市', '新竹市': '市', '嘉義市': '市'
    }
    
    def map_to_county(township_name):
        if pd.isna(township_name):
            return None
        township_name = str(township_name)
        for county in taiwan_counties.keys():
            if county in township_name:
                return county
        return None
    
    enhanced_data['縣市'] = enhanced_data['縣市及鄉鎮市區'].apply(map_to_county)
    enhanced_data = enhanced_data.dropna(subset=['縣市'])
    
    for county_name, county_level in taiwan_counties.items():
        county_shelters = enhanced_data[enhanced_data['縣市'] == county_name]
        if len(county_shelters) == 0:
            continue
        
        county_group = folium.FeatureGroup(name=f"{county_name} ({county_level}) - {len(county_shelters)}個")
        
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
                'High Risk': 'red', 'Warning': 'orange', 'Moderate': 'blue', 'Low Risk': 'green', 'Unknown': 'gray'
            }
            icon_color = risk_colors.get(risk_level, 'blue')
            
            folium.Marker(
                location=[shelter['緯度'], shelter['經度']],
                popup=f"{shelter['避難收容處所名稱']}<br>風險: {risk_level}",
                icon=folium.Icon(color=icon_color, icon=icon_name, prefix='glyphicon'),
                tooltip=f"{shelter['避難收容處所名稱']} ({risk_level})"
            ).add_to(county_group)
        
        county_group.add_to(m)
    
    # 新增圖層控制
    folium.LayerControl(position='topright', collapsed=True).add_to(m)
    
    # 統計資訊
    stats_html = f"""
    <div style="position: fixed; bottom: 10px; left: 10px; width: 350px; height: 200px; background-color: white; border:2px solid #333; z-index:9999; font-size:12px; padding: 10px; border-radius: 5px;">
    <h4 style="margin: 0 0 10px 0;">🌍 綜合測站統計</h4>
    <b>🏛️ 環保署測站:</b> {len(epa_stations)}個<br>
    <b>🌤️ 氣象署測站:</b> {len(cwb_stations)}個<br>
    <b>📊 總測站數:</b> {len(epa_stations) + len(cwb_stations)}個<br>
    <hr style="margin: 5px 0;">
    <b>🏠 避難所:</b> {len(clean_shelter_data)}個<br>
    <b>🔧 資料來源:</b> API + 手動補充<br>
    <b>📍 座標範圍:</b> 台灣全境
    </div>
    """
    
    m.get_root().html.add_child(folium.Element(stats_html))
    
    # 保存地圖
    output_file = 'outputs/comprehensive_station_map.html'
    m.save(output_file)
    print(f"\n綜合測站地圖已生成: {output_file}")
    
    # 保存測站資料
    epa_stations.to_csv('outputs/comprehensive_epa_stations.csv', index=False, encoding='utf-8-sig')
    cwb_stations.to_csv('outputs/comprehensive_cwb_stations.csv', index=False, encoding='utf-8-sig')
    
    print(f"測站資料已保存:")
    print(f"環保署: outputs/comprehensive_epa_stations.csv")
    print(f"氣象署: outputs/comprehensive_cwb_stations.csv")
    
    return m

if __name__ == "__main__":
    create_comprehensive_map()

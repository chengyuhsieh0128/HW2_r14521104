#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
檢查測站資料問題
"""

import pandas as pd

def debug_station_data():
    """檢查測站資料問題"""
    
    print("="*60)
    print("檢查測站資料問題")
    print("="*60)
    
    # 檢查環保署資料
    try:
        epa_df = pd.read_csv('outputs/real_epa_stations.csv', encoding='utf-8-sig')
        print("環保署測站資料檢查:")
        print(f"總數量: {len(epa_df)}")
        print("前5筆資料:")
        print(epa_df[['SiteName', 'County', 'Longitude', 'Latitude']].head())
        print("\n座標範圍:")
        print(f"經度: {epa_df['Longitude'].min():.3f} ~ {epa_df['Longitude'].max():.3f}")
        print(f"緯度: {epa_df['Latitude'].min():.3f} ~ {epa_df['Latitude'].max():.3f}")
        
        # 檢查台灣範圍內的測站
        taiwan_coords = epa_df[
            (epa_df['Longitude'] >= 119) & (epa_df['Longitude'] <= 122) &
            (epa_df['Latitude'] >= 21) & (epa_df['Latitude'] <= 26)
        ]
        print(f"\n台灣範圍內測站: {len(taiwan_coords)}")
        print(f"台灣範圍外測站: {len(epa_df) - len(taiwan_coords)}")
        
        if len(epa_df) - len(taiwan_coords) > 0:
            print("\n台灣範圍外的測站:")
            outside = epa_df[
                ~((epa_df['Longitude'] >= 119) & (epa_df['Longitude'] <= 122) &
                  (epa_df['Latitude'] >= 21) & (epa_df['Latitude'] <= 26))
            ]
            print(outside[['SiteName', 'County', 'Longitude', 'Latitude']].head(10))
        
    except Exception as e:
        print(f"讀取環保署資料失敗: {e}")
    
    print("\n" + "="*60)
    
    # 檢查氣象局資料
    try:
        cwb_df = pd.read_csv('outputs/real_cwb_stations.csv', encoding='utf-8-sig')
        print("氣象局測站資料檢查:")
        print(f"總數量: {len(cwb_df)}")
        print("前10筆資料:")
        print(cwb_df[['StationName', 'County', 'Longitude', 'Latitude']].head(10))
        print("\n座標範圍:")
        print(f"經度: {cwb_df['Longitude'].min():.3f} ~ {cwb_df['Longitude'].max():.3f}")
        print(f"緯度: {cwb_df['Latitude'].min():.3f} ~ {cwb_df['Latitude'].max():.3f}")
        
        # 檢查有效座標數量
        valid_coords = cwb_df[
            (cwb_df['Longitude'] != 0) & (cwb_df['Latitude'] != 0) &
            (cwb_df['Longitude'] >= 119) & (cwb_df['Longitude'] <= 122) &
            (cwb_df['Latitude'] >= 21) & (cwb_df['Latitude'] <= 26)
        ]
        print(f"\n有效座標數量: {len(valid_coords)}")
        print(f"無效座標數量: {len(cwb_df) - len(valid_coords)}")
        
        if len(valid_coords) > 0:
            print("\n有效座標測站範例:")
            print(valid_coords[['StationName', 'County', 'Longitude', 'Latitude']].head(10))
        
        if len(cwb_df) - len(valid_coords) > 0:
            print("\n無效座標測站範例:")
            invalid = cwb_df[
                ~((cwb_df['Longitude'] != 0) & (cwb_df['Latitude'] != 0) &
                  (cwb_df['Longitude'] >= 119) & (cwb_df['Longitude'] <= 122) &
                  (cwb_df['Latitude'] >= 21) & (cwb_df['Latitude'] <= 26))
            ]
            print(invalid[['StationName', 'County', 'Longitude', 'Latitude']].head(10))
        
    except Exception as e:
        print(f"讀取氣象局資料失敗: {e}")
    
    print("\n" + "="*60)
    print("問題分析與建議:")
    print("1. 環保署資料可能包含國外測站")
    print("2. 氣象局資料可能有解析錯誤")
    print("3. 需要過濾只保留台灣範圍內的測站")
    print("4. 需要檢查API回應格式")

if __name__ == "__main__":
    debug_station_data()

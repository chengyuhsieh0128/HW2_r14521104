#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
檢查修正後測站資料
"""

import pandas as pd

def check_fixed_stations():
    """檢查修正後測站資料"""
    
    print("="*60)
    print("檢查修正後測站資料")
    print("="*60)
    
    # 檢查修正後氣象局資料
    try:
        cwb_df = pd.read_csv('outputs/fixed_cwb_stations.csv', encoding='utf-8-sig')
        print("修正後氣象局測站資料檢查:")
        print(f"總數量: {len(cwb_df)}")
        print("前10筆資料:")
        print(cwb_df[['StationName', 'County', 'Longitude', 'Latitude']].head(10))
        print("\n座標範圍:")
        print(f"經度: {cwb_df['Longitude'].min():.3f} ~ {cwb_df['Longitude'].max():.3f}")
        print(f"緯度: {cwb_df['Latitude'].min():.3f} ~ {cwb_df['Latitude'].max():.3f}")
        
        # 檢查有效座標數量
        valid_coords = cwb_df[
            (cwb_df['Longitude'] != 0) & (cwb_df['Latitude'] != 0)
        ]
        print(f"\n有效座標數量: {len(valid_coords)}")
        
        if len(valid_coords) > 0:
            print("\n有效座標測站範例:")
            print(valid_coords[['StationName', 'County', 'Longitude', 'Latitude']].head(10))
        
    except Exception as e:
        print(f"讀取修正後氣象局資料失敗: {e}")
    
    print("\n" + "="*60)
    
    # 檢查避難所座標問題
    try:
        shelter_data = pd.read_csv("data/避難收容處所點位檔案v9.csv", encoding='utf-8')
        
        # 清理座標
        shelter_data['經度'] = pd.to_numeric(shelter_data['經度'], errors='coerce')
        shelter_data['緯度'] = pd.to_numeric(shelter_data['緯度'], errors='coerce')
        
        print("避難所座標問題檢查:")
        print(f"總記錄數: {len(shelter_data)}")
        
        # 檢查異常座標
        outliers = shelter_data[
            (shelter_data['經度'] == 0) | (shelter_data['緯度'] == 0) |
            (shelter_data['經度'] < 119) | (shelter_data['經度'] > 122) |
            (shelter_data['緯度'] < 21) | (shelter_data['緯度'] > 26)
        ]
        
        print(f"異常座標數量: {len(outliers)}")
        
        if len(outliers) > 0:
            print("\n異常座標範例:")
            print(outliers[['避難收容處所名稱', '經度', '緯度']].head(10))
        
        # 檢查有效座標
        valid_shelters = shelter_data[
            (shelter_data['經度'] != 0) & (shelter_data['緯度'] != 0) &
            (shelter_data['經度'] >= 119) & (shelter_data['經度'] <= 122) &
            (shelter_data['緯度'] >= 21) & (shelter_data['緯度'] <= 26)
        ]
        
        print(f"\n有效座標避難所數量: {len(valid_shelters)}")
        
        if len(valid_shelters) > 0:
            print("\n有效座標避難所範例:")
            print(valid_shelters[['避難收容處所名稱', '經度', '緯度']].head(10))
        
    except Exception as e:
        print(f"讀取避難所資料失敗: {e}")
    
    print("\n" + "="*60)
    print("問題分析與解決方案:")
    print("1. API資料解析問題 - 已修正座標解析邏輯")
    print("2. 座標範圍過濾 - 只保留台灣範圍內測站")
    print("3. 避難所座標問題 - 需要進一步檢查名稱與位置對應")
    print("4. 建議使用手動修正的測站資料作為備用方案")

if __name__ == "__main__":
    check_fixed_stations()

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
檢查避難所座標問題
"""

import pandas as pd
import numpy as np

def check_shelter_coordinates():
    """檢查避難所座標問題"""
    
    # 載入資料
    df = pd.read_csv('data/避難收容處所點位檔案v9.csv', encoding='utf-8')
    
    # 清理座標資料
    df['經度'] = pd.to_numeric(df['經度'], errors='coerce')
    df['緯度'] = pd.to_numeric(df['緯度'], errors='coerce')
    
    print('避難所座標檢查報告:')
    print(f'總記錄數: {len(df)}')
    print(f'有效座標數: {len(df.dropna(subset=["經度", "緯度"]))}')
    
    # 檢查座標範圍
    valid_coords = df[
        (df['經度'] >= 119) & (df['經度'] <= 122) &
        (df['緯度'] >= 21) & (df['緯度'] <= 26)
    ]
    
    print(f'台灣範圍內座標數: {len(valid_coords)}')
    
    # 檢查異常座標
    outliers = df[
        (df['經度'] == 0) | (df['緯度'] == 0) |
        (df['經度'] < 119) | (df['經度'] > 122) |
        (df['緯度'] < 21) | (df['緯度'] > 26)
    ]
    
    print(f'異常座標數: {len(outliers)}')
    print('\n異常座標樣本:')
    print(outliers[['避難收容處所名稱', '經度', '緯度']].head(10))
    
    # 檢查座標分佈
    print('\n座標分佈統計:')
    print(f'經度範圍: {df["經度"].min():.3f} to {df["經度"].max():.3f}')
    print(f'緯度範圍: {df["緯度"].min():.3f} to {df["緯度"].max():.3f}')
    
    # 檢查可能的TWD97座標
    twd97_coords = df[
        (df['經度'] >= 150000) & (df['經度'] <= 350000) &
        (df['緯度'] >= 2400000) & (df['緯度'] <= 2800000)
    ]
    
    print(f'\n可能的TWD97座標數: {len(twd97_coords)}')
    if len(twd97_coords) > 0:
        print('TWD97座標樣本:')
        print(twd97_coords[['避難收容處所名稱', '經度', '緯度']].head(5))
    
    # 保存異常座標報告
    outliers.to_csv('outputs/coordinate_issues_report.csv', index=False, encoding='utf-8-sig')
    print(f'\n異常座標報告已保存至: outputs/coordinate_issues_report.csv')
    
    return valid_coords, outliers

if __name__ == "__main__":
    check_shelter_coordinates()

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
詳細檢查API問題
"""

import requests
import json
import warnings
warnings.filterwarnings('ignore')

def debug_epa_api():
    """詳細檢查環境部API"""
    print("="*60)
    print("檢查環境部API問題")
    print("="*60)
    
    # 環保署API金鑰
    api_key = "ccc1b64a-da11-4a3a-bfa0-06e0cff0d934"
    
    # 嘗試多個API端點
    apis = [
        "https://data.moenv.gov.tw/api/v2/aqx_p_432?limit=1000",
        "https://data.moenv.gov.tw/api/v2/aqx_p_01?limit=1000",
        "https://data.moenv.gov.tw/api/v2/aqx_p_02?limit=1000",
        "https://data.moenv.gov.tw/api/v2/aqx_p_432",
        "https://data.moenv.gov.tw/api/v2/aqx_p_432?format=json"
    ]
    
    for api_url in apis:
        print(f"\n嘗試API: {api_url}")
        try:
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
                'Accept': 'application/json',
                'Authorization': f'Bearer {api_key}' if api_key else None
            }
            
            print(f"請求標頭: {headers}")
            
            response = requests.get(api_url, headers=headers, timeout=30, verify=False)
            print(f"狀態碼: {response.status_code}")
            print(f"回應標頭: {dict(response.headers)}")
            print(f"回應長度: {len(response.text)}")
            print(f"回應前200字元: {response.text[:200]}")
            
            if response.text.strip():
                try:
                    data = response.json()
                    print(f"JSON解析成功!")
                    if 'records' in data:
                        print(f"找到records欄位，長度: {len(data['records'])}")
                        if data['records']:
                            print(f"第一筆資料: {data['records'][0]}")
                    else:
                        print(f"JSON結構: {list(data.keys())}")
                except json.JSONDecodeError as e:
                    print(f"JSON解析失敗: {e}")
                    print(f"原始回應: {response.text}")
            else:
                print("回應為空")
                
        except Exception as e:
            print(f"請求失敗: {e}")

def debug_cwb_api():
    """詳細檢查氣象署API"""
    print("\n" + "="*60)
    print("檢查氣象署API問題")
    print("="*60)
    
    # 氣象署API金鑰
    api_key = "CWA-497E50F1-FAE9-402B-87FA-71886A6A7652"
    
    # 嘗試多個API端點
    apis = [
        f"https://opendata.cwa.gov.tw/api/v1/rest/datastore/O-A0001-001?Authorization={api_key}&limit=1000",
        f"https://opendata.cwa.gov.tw/api/v1/rest/datastore/O-A0003-001?Authorization={api_key}&limit=1000",
        f"https://opendata.cwa.gov.tw/api/v1/rest/datastore/O-A0005-001?Authorization={api_key}&limit=1000",
        f"https://opendata.cwa.gov.tw/api/v1/rest/datastore/O-A0001-001?Authorization={api_key}",
        f"https://opendata.cwa.gov.tw/api/v1/rest/datastore/O-A0001-001"
    ]
    
    for api_url in apis:
        print(f"\n嘗試API: {api_url}")
        try:
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
                'Accept': 'application/json'
            }
            
            print(f"請求標頭: {headers}")
            
            response = requests.get(api_url, headers=headers, timeout=30, verify=False)
            print(f"狀態碼: {response.status_code}")
            print(f"回應標頭: {dict(response.headers)}")
            print(f"回應長度: {len(response.text)}")
            print(f"回應前200字元: {response.text[:200]}")
            
            if response.text.strip():
                try:
                    data = response.json()
                    print(f"JSON解析成功!")
                    print(f"JSON結構: {list(data.keys())}")
                    if 'success' in data:
                        print(f"成功狀態: {data['success']}")
                    if 'records' in data:
                        print(f"找到records欄位")
                        if isinstance(data['records'], dict):
                            print(f"records是字典，鍵值: {list(data['records'].keys())}")
                            if 'Station' in data['records']:
                                print(f"找到Station，長度: {len(data['records']['Station'])}")
                                if data['records']['Station']:
                                    print(f"第一筆資料: {data['records']['Station'][0]}")
                except json.JSONDecodeError as e:
                    print(f"JSON解析失敗: {e}")
                    print(f"原始回應: {response.text}")
            else:
                print("回應為空")
                
        except Exception as e:
            print(f"請求失敗: {e}")

if __name__ == "__main__":
    debug_epa_api()
    debug_cwb_api()

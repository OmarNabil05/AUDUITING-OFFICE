#!/usr/bin/env python3
"""اختبار سريع لجميع الواجهات"""
import time
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

driver = webdriver.Chrome()
api = "http://127.0.0.1:3333"

try:
    print("🧪 اختبار الواجهات (UIs)")
    print("=" * 60)
    
    driver.get(api)
    time.sleep(2)
    
    modules = [
        ("🏢 العملاء", "pm-clients"),
        ("✅ المهام", "pm-tasks"),
        ("📄 العقود", "pm-contracts"),
        ("🚗 المأموريات", "pm-missions"),
        ("📁 الأرشيف والمستندات", "pm-documents"),
    ]
    
    for label, module_name in modules:
        try:
            # ابحث عن الرابط
            link = driver.find_element(By.XPATH, f"//a[contains(text(), '{label.split()[-1]}')]")
            driver.execute_script("arguments[0].click();", link)
            time.sleep(2)
            
            # تحقق من وجود الإطار
            iframe = WebDriverWait(driver, 5).until(
                EC.presence_of_element_located((By.TAG_NAME, "iframe"))
            )
            
            # احصل على عدد الصفوف في الجدول
            try:
                driver.switch_to.frame(iframe)
                rows = driver.find_elements(By.TAG_NAME, "tr")
                print(f"✅ {label:30} → صفحة تحمل ({len(rows)} صفوف)")
                driver.switch_to.default_content()
            except:
                print(f"⚠️ {label:30} → صفحة تحمل (لا توجد بيانات)")
                driver.switch_to.default_content()
                
        except Exception as e:
            print(f"❌ {label:30} → خطأ: {str(e)[:30]}")
    
    print("=" * 60)
    
finally:
    driver.quit()

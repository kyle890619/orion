import numpy as np 
import pandas as pd 
from operator import itemgetter, attrgetter
#import pytesseract
import re
import PIL.Image
import PIL.ImageDraw
from PIL import *
from PIL import ImageEnhance
import shutil
import datetime
#from PIL import ImageEnhance
#from PIL import 
import shutil
#import cv2
import os
import os.path
import easyocr
import logging
import sqlalchemy
from sqlalchemy import create_engine
from sqlalchemy.types import NVARCHAR, Integer, Float,VARCHAR
from dbutils.pooled_db import PooledDB
import json
import shutil
import os
import cx_Oracle

import util_orion

#dsnStr = cx_Oracle.makedsn(ip, port, service_name=tnsname)
import cx_Oracle
from sqlalchemy import create_engine


## oracle coneect string 
#ocr_account = "daanalysis"
#ocr_pwd = "Daan$515"
#ocr_dbip = "192.168.91.8"
#ocr_dbport = "1521"
#ocr_tnsname = "tdc"

ocr_account, ocr_pwd, ocr_dbip, ocr_dbport, ocr_service_name = util_orion.load_dcms_SL_DISTRCONFIRM_cfg()

ocr_dsnStr = cx_Oracle.makedsn(ocr_dbip, ocr_dbport, service_name = ocr_service_name)
ocr_pool = PooledDB(cx_Oracle,mincached=1, maxconnections=100, blocking = True, ping=1, user = ocr_account,password = ocr_pwd,dsn = ocr_dsnStr) ## connection pool 
#conn_string = f'oracle+cx_oracle://{account}:{pwd}@{dbip}:{dbport}/{tnsname}'
#conn_string = "oracle+cx_oracle://%s:%s@%s" %(ocr_account, ocr_pwd, ocr_dsnStr)
#con = cx_Oracle.connect(account,pwd,dsnStr)

def get_connection():
    return ocr_pool.connection()

#conn = cx_Oracle.connect('daanalysis/Daan$515@192.168.91.8:1521/tdc')
#cur =conn.cursor()



 # 要執行的SQL查詢語法
sql_query = """ 
SELECT *
FROM  dcms.SL_DISTRCONFIRM 
where no_prefix = :param_value1 and distr_confirm_no=:param_value2 and distr_del_type = :param_value3 and no_check_no = :param_value4 and accept_date = TO_DATE(:param_value5,'YYYY-MM-DD')
"""




 ## TFM/TDC配別轉換
 ## 假資料，未來會變成直接query 成一個df 
fake_df = pd.DataFrame({"DEL_TYPE": ["01", "02", "03", "04","05","06","06","07","08","08","10","11","12","13","99"],
"CUST_DEL_TYPE": ["01","11","21","31","41","51","51","71","22","61","12","13","42","04","91"]},) ## 假資料，未來會變成直接query 成一個df 
## 把query 出的df 先轉成列表再轉成字典
jsonList=[] 
jsonList2 = []
for i in fake_df['CUST_DEL_TYPE']:
    jsonList.append(i)
for j in fake_df['DEL_TYPE']:
    jsonList2.append(j)
    
#DISTR_DEL_TYPE = '51'    
#print (jsonList)
#print (jsonList2)
result_dict_DEL = dict(zip(jsonList,jsonList2)) ## 兩個欄位組成字典
#print (result_dict)
#print (DEL_TYPE)



## 因為日期未來會新增，故使用date 函數自動輸出今天日期作為路徑變數名稱
date = datetime.date.today()
date_string = date.strftime("%Y-%m-%d")
print (date_string)
#date = date.replace('-','') 

reader = easyocr.Reader(['en','ch_tra'],gpu = True) ## 調用GPU資源加速，函數外已有全域變數

## 檢驗是否是合法日期函數
def is_valid_date(date_string, format_string):
    try:
        datetime.datetime.strptime(date_string, format_string)
        return True
    except ValueError:
        return False

## build OCR funcrion 
def OCR_Process(img,rawfileName,fileServerPath):
    try:
        # 讀取圖像文件的代碼
        #image = Image.open('image.jpg')
        
        #fake_df = ["01", "02", "03", "04","05","06","06","07","08","08","10","11","12","13","99"] ## 全台配別（寫入資料庫專用）
        fake_df =["01","11","21","31","41","51","51","71","22","61","12","13","42","04","91"] ## 全家配別（確認書專用）
        #filepath = '/mnt/testforFS/test_returnsheeet_30_20221104' ## mount fileserver directory 
        #img = Image.open(filepath +'/'+ filename)
        logging.info('call ocr_proccess')

        filepath_raw_data = os.path.join(fileServerPath, 'Raw_data') ## OCR 原始檔案位置路徑
        filepath_ocr_success = os.path.join(fileServerPath, 'OCR_success') ## OCR 成功文件夾路徑
        filepath_ocr_fail = os.path.join(fileServerPath, 'OCR_fail') ##OCR 失敗文件夾路徑
        
        
        
        img = img.convert('L') ## 掃描機掃的圖片現在需要加這行程式才能跑起來，該行意思為轉為灰階


        ##########################################START OF EASYOCR ############################################

        #img_easyocr = Image.open('OCR/8.jpg')
        #img_easyocr = img_easyocr.convert('L')
        img_crop_easyocr = img.crop((1000,0,2750,400))
        enhancer = ImageEnhance.Color(img_crop_easyocr)
        img_crop_easyocr = enhancer.enhance(1)
        #img_crop_easyocr.show()
        img_crop_easyocr = np.array(img_crop_easyocr) ## easyocr 需要將圖片轉為array


        text = reader.readtext(img_crop_easyocr,allowlist ='0123456789/-')
        
        #print (text)
        sheetNo = r'[2][8]-\d{8}-\d{3}'
        DeliveryDate = r'[2][0]\d{2}/\d{2}/\d{2}'

        results_all = []
        result_dict = {}
        for i in range(0,len(text)):
            #print (text[i])
            #result = text[i][1]
            #results_all.append(result) ## 先抓出OCR結果所有元素

            #print (text[i][1])
            result = text[i][1]
            #print( text[i][2])
            result_conf = text[i][2]
            results_all.append(result) ## 先抓出OCR結果所有元素
            key =  result
            value = result_conf
            result_dict[key] = value

        result = [res for res in results_all if re.findall(sheetNo,res)] ## 單號
        #print (result)
        
        if result != []:
            result_easyocr = result[0]
            result_easyocr_conf = result_dict[result_easyocr]
            print (result_easyocr_conf)

            result_easyocr = result_easyocr.replace('-','')
            print(result_easyocr)
            logging.info('result_easyocr')
            logging.info(result_easyocr)
            SheetNo = result_easyocr
            NO_PREFIX = SheetNo[0:2] ##28
            DISTR_CONFIRM_NO = SheetNo[2:10] ## 確認書單號
            DISTR_DEL_TYPE = SheetNo[10:12]  ## 配別
            DISTR_DEL_TYPE_TDC = result_dict_DEL.get(DISTR_DEL_TYPE)  ## call key to get value
            DISTR_DEL_TYPE_TDC = str(DISTR_DEL_TYPE_TDC)
            NO_CHECK_NO = SheetNo[12:13] ## 檢核碼
            SheetNo = NO_PREFIX+DISTR_CONFIRM_NO+DISTR_DEL_TYPE_TDC+NO_CHECK_NO
            print (SheetNo)
            logging.info('SheetNo')
            logging.info(SheetNo)
            
            #if result_easyocr_conf >=0.7:
            #    result_easyocr = result_easyocr.replace('-','')
            #    print(result_easyocr)
            #    SheetNo = result_easyocr
            #    NO_PREFIX = SheetNo[0:2] ##28
            #    DISTR_CONFIRM_NO = SheetNo[2:10] ## 確認書單號
            #    DISTR_DEL_TYPE = SheetNo[10:12]  ## 配別
            #    NO_CHECK_NO = SheetNo[12:13] ## 檢核碼
            #    #print (result_easyocr_conf)
            #else:
            #    result = ['SHEETNOFAIL']
            #    result_easyocr= result[0]
            #    print(result_easyocr)
        else:
            result = ['SHEETNOFAIL']
            result_easyocr= result[0]
            print(result_easyocr)
            
        
        check_date = [res for res in results_all if re.match(DeliveryDate,res)] ## 驗收日
        logging.info('check_date--')
        logging.info(check_date)
        #print (check_date)
        '''   
            if check_date == []:
                check_date = ['CHECKDATEFAIL']
                results_date_dash_easyocr = check_date[0]
                sheepingDate = results_date_dash_easyocr
                print (results_date_dash_easyocr)
            else:
                results_date_easyocr = check_date[-1]
                results_date_dash_easyocr = results_date_easyocr.replace('/','')
                sheepingDate = results_date_dash_easyocr
                print (results_date_dash_easyocr)
        ''' 

        if check_date != []:
            results_date_easyocr = check_date[-1]
            result_date_conf = result_dict[results_date_easyocr]
            #print (result_date_conf)
            
            results_date_dash_dash_easyocr = results_date_easyocr.replace('/','-') ## for oracle querying
            print (results_date_dash_dash_easyocr) ## for oracle querying
            
            results_date_dash_easyocr = results_date_easyocr.replace('/','')
            sheepingDate = results_date_dash_easyocr
            logging.info('ocr get sheepingDate' + sheepingDate)
            print (sheepingDate)

            #if result_date_conf >= 0.7:
            #    results_date_dash_easyocr = results_date_easyocr.replace('/','')
            #    sheepingDate = results_date_dash_easyocr
            #    print (sheepingDate)
            #    #print (result_date_conf)
            #else:
            #    check_date = ['CHECKDATEFAIL']
            #    results_date_dash_easyocr = check_date[0]
            #    sheepingDate = results_date_dash_easyocr
            #    print (sheepingDate)
        

        else:
            check_date = ['CHECKDATEFAIL']
            results_date_dash_easyocr = check_date[0]
            sheepingDate = results_date_dash_easyocr
            
            print (sheepingDate)
    
        logging.info('check sheepingDate:' + sheepingDate)

        fileName_easyocr = result_easyocr+'_'+sheepingDate ## 
        #print(fileName)



        ##########################################END OF EASYOCR #############################################

        
        '''img_crop = img.crop((0,50,2800,450))## fit小白的尺寸
        #img_crop = img.crop((1340,190,1930,420))


        enhancer = ImageEnhance.Color(img_crop)
        enhancer = enhancer.enhance(1)
        enhancer = ImageEnhance.Brightness(enhancer)
        enhancer = enhancer.enhance(2.5)
        enhancer = ImageEnhance.Contrast(enhancer)
        enhancer = enhancer.enhance(2.5)
        enhancer = ImageEnhance.Sharpness(enhancer)
        img_crop = enhancer.enhance(2)

        threshold = 253
        table = []
        for i in range(256):
            if i < threshold:
                table.append(0)
            else:
                table.append(1)
        img_crop = img_crop.point(table,'1')
        
        text = pytesseract.image_to_string(img_crop,lang='eng')
        #print (text)
        ## regex 28-xxxxxxxx-xxx


        sheetNo = re.compile(r'[2][8]-\d{8}-\d{3}')
        DeliveryDate = re.compile(r'[2][0]\d{2}/\d{2}/\d{2}')
        result = sheetNo.findall(text)
        result_date = DeliveryDate.findall(text)

        if result == []:
            result = ['TESSSHEETNOFAIL']
            results= result[0]
            print(results)
        else:
            result = result[0]
            result = list(map(lambda x:x.replace("-",''),result))
            results= str(result).join(result)
            results = str("").join(result)
            results = str(results[0:14])
            SheetNo = results
            NO_PREFIX = SheetNo[0:2] ##28
            DISTR_CONFIRM_NO = SheetNo[2:10] ## 確認書單號
            DISTR_DEL_TYPE = SheetNo[10:12]  ## 配別
            NO_CHECK_NO = SheetNo[12:13] ## 檢核碼
            #print(NO_PREFIX)
            #print (DISTR_CONFIRM_NO)
            #print(DISTR_DEL_TYPE)
            #print (NO_CHECK_NO)
            #print (SheetNo)
            #img_crop.show()
            print(results)

        if result_date == []:
            result_date = ['TESSCHECKDATEFAIL']
            results_date_dash_tessocr = result_date[0]
            print (results_date_dash_tessocr)
        else:
            results_date_dash_tessocr = result_date[-1]
            #results_date= str(result_date).join(result_date)
            #results_date= str("").join(result_date)
            #results_date = str(results_date[0:11])
            results_date_dash_tessocr = results_date_dash_tessocr.replace('/','')
            sheepingDate = results_date_dash_tessocr
            #print(results_date)
            print(results_date_dash_tessocr)
            #img_crop_2.show()
        
        filename = results+'_'+results_date_dash_tessocr
        #print (filename)
        logging.info("tesseract: " + filename)'''




        #if filename == fileName_easyocr:
        #    logging.info('easyocr與tesseract結果相同')
        #    # 測試日期合法性
        date_string = str(fileName_easyocr[14:22]) ## 把檔名的日期變成字串
        format_string = '%Y%m%d' ## 對趙的日期格式
        #if not df.empty and len(df) == 1:
        if len(fileName_easyocr) == 22:
            if is_valid_date(date_string, format_string) == False   or fileName_easyocr[10:12] not in fake_df:
                shutil.copy(filepath_raw_data+'/'+rawfileName, filepath_ocr_fail+'/'+rawfileName) 
                os.remove(filepath_raw_data +'/'+rawfileName) ## 刪除舊的檔案
                logging.info('OCR_FAIL:the date is invalid!')
                return 'OCR_FAIL'     
            
            conn = get_connection()
            cur = conn.cursor()
            logging.info('results_date_dash_dash_easyocr:' + results_date_dash_dash_easyocr)
            cur.execute(sql_query,param_value1 = NO_PREFIX,param_value2 = DISTR_CONFIRM_NO,param_value3=DISTR_DEL_TYPE_TDC,param_value4=NO_CHECK_NO,param_value5=results_date_dash_dash_easyocr)   
            query_result = cur.fetchone() 
            cur.close()
            conn.close()

            if  query_result is None :
                shutil.copy(filepath_raw_data+'/'+rawfileName, filepath_ocr_fail+'/'+rawfileName) 
                os.remove(filepath_raw_data +'/'+rawfileName) ## 刪除舊的檔案
                logging.info('OCR_FAIL:can not find info in database!')
                return 'OCR_FAIL'
            else:
                ## move file from raw_data folder to success folder
                shutil.copy(filepath_raw_data +'/'+rawfileName, filepath_ocr_success +'/'+f"{fileName_easyocr}.jpg") 
                os.remove(filepath_raw_data +'/'+rawfileName) ## 刪除舊的檔案
                return [result_easyocr, sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DISTR_DEL_TYPE,NO_CHECK_NO]
        else:
            ## move file from raw_data folder to fail folder
            shutil.copy(filepath_raw_data+'/'+rawfileName, filepath_ocr_fail+'/'+rawfileName) 
            os.remove(filepath_raw_data +'/'+rawfileName) ## 刪除舊的檔案
            
            logging.info('OCR_FAIL:the length is not equal to 22!')
            return 'OCR_FAIL'
        conn.close()
    except OSError as oserr:
        shutil.copy(filepath_raw_data+'/'+rawfileName, filepath_ocr_fail+'/'+rawfileName) 
        os.remove(filepath_raw_data +'/'+rawfileName) ## 刪除舊的檔案
        logging.info(rawfileName +' ' + 'is detected truncate and moved to fail folder')
        return 'OCR_FAIL'
    except Exception as e:
        logging.error(f"An unexpected error occurred: {e}")
        shutil.copy(filepath_raw_data+'/'+rawfileName, filepath_ocr_fail+'/'+rawfileName) 
        os.remove(filepath_raw_data +'/'+rawfileName)
        logging.info(f"An unexpected error occurred while processing {rawfileName}. File moved to fail folder.")
        return 'OCR_FAIL'

   
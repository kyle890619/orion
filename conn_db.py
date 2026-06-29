## build insert_db function 
import pymysql
import sqlalchemy
from sqlalchemy import create_engine
from sqlalchemy.types import NVARCHAR, Integer, Float,VARCHAR
import json
import shutil
import os
import cx_Oracle
from sqlalchemy import create_engine
from dbutils.pooled_db import PooledDB
import traceback
import pandas as pd 

import logging

import util_orion

## oracle coneect string 
#account = "daanalysis"
#pwd = "Daan$515"
#dbip = "10.128.0.60"
#dbport = "1521"
#tnsname = "tdctest"

account, pwd, dbip, dbport, service_name = util_orion.load_exch_imageidentify_cfg()

dsnStr = cx_Oracle.makedsn(dbip, dbport, service_name = service_name)
pool = PooledDB(cx_Oracle,mincached=1, maxconnections=100, blocking = True, ping=1, user = account,password = pwd,dsn = dsnStr) ## connection pool 
#conn_string = f'oracle+cx_oracle://{account}:{pwd}@{dbip}:{dbport}/{tnsname}'
#conn_string = "oracle+cx_oracle://%s:%s@%s" %(account, pwd, dsnStr)
#con = cx_Oracle.connect(account,pwd,dsnStr)
#con = pool.connection()

def get_connection():
    return pool.connection()


#engine = create_engine(conn_string, encoding= 'utf8') # 這個應該沒用到了
dtypedict = {'object':VARCHAR(length=255),'int':Integer(),'float':Float()} # yolo.py 會用到, 要轉型態



## 因為日期未來會新增，故 使用date 函數自動輸出今天日期作為路徑變數名稱，不需要可以再拿掉
#date = datetime.date.today()
#date = str(date)
#date = date.replace('-','') 



def INSERT_DB(Table1,YOLO_filename,fileServerPath,yolo_status):
    logging.info('call insert db')
    logging.info(Table1['QTY'])

    filepath_yolo_success = os.path.join(fileServerPath, 'YOLO_success') ## yolo成功文件夾路徑
    filepath_yolo_fail = os.path.join(fileServerPath, 'YOLO_fail') ## yolo 失敗文件夾路徑
    filepath_ocr_archived = os.path.join(fileServerPath, 'Archived') ##  歸檔位置路徑

    con = get_connection()  

    print('yolo_status: ' + yolo_status)

    #rows = [tuple(x) for x in Table1.values]
    # 在轉換為元組列表時處理 NaN, 轉換為None
    rows = [tuple(x if not pd.isna(x) else None for x in row) for row in Table1.values]
    print (rows)
    logging.info(rows)
    print('in yolo_status')         
    print('conndb1')
    #Table1.to_sql('IMAGEIDENTIFY'.lower(), engine, index= False,if_exists = 'append')
    ## 加入刪除資料程式
    
    logging.info('cur.execute - delete start')
    cur = con.cursor()
    cur.execute("DELETE FROM exch.imageidentify WHERE DISTR_CONFIRM_NO = '{}' and DISTR_DEL_TYPE = '{}'".format(rows[0][2],rows[0][3]))
    con.commit()
    cur.close()
    logging.info('cur.execute - delete end')
    try:
        if yolo_status == 'success':
            logging.info('yolo success - flag1')
            cur = con.cursor()
            cur.executemany('''INSERT INTO exch.imageidentify (DC_NO,NO_PREFIX,DISTR_CONFIRM_NO,DISTR_DEL_TYPE,NO_CHECK_NO,ACCEPT_DATE,FUNC_KIND,LOCATION,QTY,RECEIVER,STORE_CHAPTER,RECEIPT,USER_ID,UPDATE_TIME,ERR_STATUS,ERR_ID,FUNC_ID) VALUES (:1,:2,:3,:4,:5,:6,:7,:8,:9,:10,:11,:12,:13,:14,:15,:16,:17)''',rows)
            con.commit()
            cur.close()
            #con.close()
            shutil.copy(filepath_yolo_success +'/'+YOLO_filename, filepath_ocr_archived+'/'+YOLO_filename)  
            logging.info('yolo success - flag2')

            con.close()
            return Table1, "INSERT_SUCCESS!!!"
        else:
            #rows = [tuple(x) for x in Table1.values]
            #print (rows)
            #logging.info(rows)
            #logging.info(rows)
            #Table1.to_sql('IMAGEIDENTIFY'.lower(), engine, index= False,if_exists = 'append')
            logging.info('yolo fail - flag1')
            cur = con.cursor()
            cur.executemany('''INSERT INTO exch.imageidentify (DC_NO,NO_PREFIX,DISTR_CONFIRM_NO,DISTR_DEL_TYPE,NO_CHECK_NO,ACCEPT_DATE,FUNC_KIND,LOCATION,QTY,RECEIVER,STORE_CHAPTER,RECEIPT,USER_ID,UPDATE_TIME,ERR_STATUS,ERR_ID,FUNC_ID) VALUES (:1,:2,:3,:4,:5,:6,:7,:8,:9,:10,:11,:12,:13,:14,:15,:16,:17)''',rows)
            con.commit()
            cur.close()
            #con.close()
            #shutil.copy(filepath_yolo_fail +'/'+YOLO_filename, filepath_ocr_archived+'/'+YOLO_filename)   
            ## 因為失敗還要手動調整最後才移動單據，所以失敗單據先不移動
            logging.info('yolo fail - flag2')

            con.close()
            return Table1, "YOLO_FAIL_RESULTS_INSERT_SUCCESS!!!"
    except cx_Oracle.IntegrityError as e:
        error_obj, = e.args
        print("Primary key already exists")
        print("Error Code:", error_obj.code)
        print("Error Message:", error_obj.message)
        logging.info("Primary key already exists")
        logging.exception("message")
        con.close()
        return 'Primary key already exists'
    except Exception as err:  
        logging.info('error: conn_db.py')
        logging.exception("message")
        con.close()
        return 'DB UNKNOWN ERROR'
    

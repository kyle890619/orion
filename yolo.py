import numpy as np 
import pandas as pd 
import PIL.ImageDraw
from PIL import *

import datetime
import shutil
import os
import os.path
import datetime

import logging
import json

import yolo_new_label_parser


## 因為日期未來會新增，故使用date 函數自動輸出今天日期作為路徑變數名稱，不需要可以再拿掉
#date = datetime.date.today()
#date = str(date)
#date = date.replace('-','') 

##
## 從設定檔取得DC ID
##
## get DC_NO
def DC_NO_FUNC():
    with open("/opt/orion/config.json") as jsonFile:
        data = json.load(jsonFile)
        DC_NO = data['dc_id'] 
    return DC_NO

#######################################################################
# 判斷整張配書的辨識結果為fail or success
# 只要有一格的信心呈度小於門檻值, 那整張就會fail, 需要重新手動輸入
#######################################################################
def verify_form_is_over_confident(form_is_over_confident,cell_is_over_confident):
    if form_is_over_confident:
        if cell_is_over_confident:
            return True
        else:
            return False
    else:
        return False    

##fake list
#DC_NO =['1']
DC_NO = list(DC_NO_FUNC())
USER_ID = ['']
UPDATE_TIME = ['']
ERR_STATUS =['']
ERR_ID = ['']
FUNC_ID = ['']


# sample data 
# build YOLO PARSER function return list version for api 1 
def YOLO_PARSER(sheepingDate,SheetNo,dict_prediction,fileServerPath):

## ------------------------------------取得當前時間---------------------------------------------
    loc_dt = datetime.datetime.now()
    loc_dt_format = loc_dt.strftime("%Y-%m-%d %H:%M:%S")

    null_value = [''] ##空值用 

 ## ------------------------------------取得檔案名稱與路徑---------------------------------------------
            
    
    file_name = SheetNo+'_'+sheepingDate+'.jpg'
    logging.info('call yolo_parser')

    
    filepath_ocr_success = os.path.join(fileServerPath, 'OCR_success') ## OCR 成功文件夾路徑
    filepath_yolo_tmp = os.path.join(fileServerPath, 'YOLO_tmp') ## YOLO文件暫存區
    filepath_yolo_success = os.path.join(fileServerPath, 'YOLO_success') ## YOLO成功文件夾路徑
    filepath_yolo_fail = os.path.join(fileServerPath, 'YOLO_fail') ##YOLO失敗文件夾路徑


    ##－－－－－－－－－－－－－－－－－－－－－－－－單號拆解開始－－－－－－－－－－－－－－－－－－－－－－－－－－－－－
  
    NO_PREFIX = SheetNo[0:2] ##28
    DISTR_CONFIRM_NO = SheetNo[2:10] ## 確認書單號
    DISTR_DEL_TYPE = SheetNo[10:12]  ## 配別
    
    NO_CHECK_NO = SheetNo[12:13] ## 檢核碼
    
    ##－－－－－－－－－－－－－－－－－－－－－－－－單號拆解結束－－－－－－－－－－－－－－－－－－－－－－－－－－－－－

    
    LabelIndex = [1,2,3,4,5,6]
    Labelresult_null = ['null','null','null','null','null','null','null','null','null','null','null','null','null','null','null','null','null','null']
    Lableresult_zero = [0]
  
   
    ##－－－－－－－－－－－－－－－－－－－－－－－－配別轉換開始－－－－－－－－－－－－－－－－－－－－－－－－－－－－－
    # 配別對應表放在 Y:\部內資料區\配送確認書\配別對照表_20250303.xlsx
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
    result_dict = dict(zip(jsonList,jsonList2)) ## 兩個欄位組成字典
    #print (result_dict)
    DEL_TYPE = result_dict.get(DISTR_DEL_TYPE)  ## call key to get value
    #print (DEL_TYPE)
    
    ##－－－－－－－－－－－－－－－－－－－－－－－配別轉換結束－－－－－－－－－－－－－－－－－－－－－－－－－－－－－－


    #LabelIndex_1 = [7,8,9,10,11,12,13,14,15,16,17,18]
    ## mapping the probability of label(for abnormal cases)
    ##model index for 3 differnet detection areas
    Model_index = ['1','2','3'] ## for send, receice,receiveitems 
    #print (SheetNo[0][10:12])
    
   
    # －－－－－－－－－－－－－－－－－－－－－－－開始處理 v7 辩識出來的結果－－－－－－－－－－－－－－－－－－－－－－－－－－－－－－
    #print (dict_prediction)

    have_stamp = yolo_new_label_parser.check_stamp(dict_prediction)
    logging.info('have stampe:' + have_stamp)
    
    have_sign = yolo_new_label_parser.check_sign(dict_prediction)
    logging.info('have sign:' +  have_sign)
    
    is_no_barcode = yolo_new_label_parser.check_barcode(dict_prediction)
    logging.info('have barcode:' + is_no_barcode)
    
    yolo_index_dict = {}
    
    # 記錄是否有低於信心程度的格子, 如果有那就會被判斷為辨識失敗
    form_is_over_confident = True

    #發出
    yolo_index_1_dict = {}
    number11, over_conf_11 = yolo_new_label_parser.get_cell_numbers_in_row1_12(1,1,dict_prediction)
    if not over_conf_11:
        number11 = None
    form_is_over_confident = verify_form_is_over_confident(form_is_over_confident, over_conf_11)
    logging.info('1,1 is ' + str(number11))
    yolo_index_1_dict.__setitem__(1,str(number11))
    
    number21, over_conf_21 = yolo_new_label_parser.get_cell_numbers_in_row1_12(2,1,dict_prediction)
    if not over_conf_21:
        number21 = None
    form_is_over_confident = verify_form_is_over_confident(form_is_over_confident, over_conf_21)
    logging.info('2,1 is ' + str(number21))
    yolo_index_1_dict.__setitem__(2,str(number21))
    
    number31, over_conf_31 = yolo_new_label_parser.get_cell_numbers_in_row1_12(3,1,dict_prediction)
    if not over_conf_31:
        number31 = None
    form_is_over_confident = verify_form_is_over_confident(form_is_over_confident, over_conf_31)
    logging.info('3,1 is ' + str(number31))
    yolo_index_1_dict.__setitem__(3,str(number31))
    
    number41, over_conf_41 = yolo_new_label_parser.get_cell_numbers_in_row1_12(4,1,dict_prediction)
    if not over_conf_41:
        number41 = None
    form_is_over_confident = verify_form_is_over_confident(form_is_over_confident, over_conf_41)
    logging.info('4,1 is ' + str(number41))
    yolo_index_1_dict.__setitem__(4,str(number41))
    
    number51, over_conf_51 = yolo_new_label_parser.get_cell_numbers_in_row1_12(5,1,dict_prediction)
    if not over_conf_51:
        number51 = None
    form_is_over_confident = verify_form_is_over_confident(form_is_over_confident, over_conf_51)
    logging.info('5,1 is ' + str(number51))
    yolo_index_1_dict.__setitem__(5,str(number51))
    
    number61, over_conf_61 = yolo_new_label_parser.get_cell_numbers_in_row1_12(6,1,dict_prediction)
    if not over_conf_61:
        number61 = None
    form_is_over_confident = verify_form_is_over_confident(form_is_over_confident, over_conf_61)
    logging.info('6,1 is ' + str(number61))
    yolo_index_1_dict.__setitem__(6,str(number61))
    yolo_index_dict.__setitem__(1,yolo_index_1_dict)
    
    #回收
    yolo_index_2_dict = {}

    number12, over_conf_12 = yolo_new_label_parser.get_cell_numbers_in_row1_12(1,2,dict_prediction)
    if not over_conf_12:
        number12 = None
    form_is_over_confident = verify_form_is_over_confident(form_is_over_confident, over_conf_12)
    logging.info('1,2 is ' + str(number12))
    yolo_index_2_dict.__setitem__(1,str(number12))
    
    number22, over_conf_22 = yolo_new_label_parser.get_cell_numbers_in_row1_12(2,2,dict_prediction)
    if not over_conf_22:
        number22 = None
    form_is_over_confident = verify_form_is_over_confident(form_is_over_confident, over_conf_22)
    logging.info('2,2 is ' + str(number22))
    yolo_index_2_dict.__setitem__(2,str(number22))
    
    number32, over_conf_32 = yolo_new_label_parser.get_cell_numbers_in_row1_12(3,2,dict_prediction)
    if not over_conf_32:
        number32 = None
    form_is_over_confident = verify_form_is_over_confident(form_is_over_confident, over_conf_32)
    logging.info('3,2 is ' + str(number32))
    yolo_index_2_dict.__setitem__(3,str(number32))
    
    number42, over_conf_42 = yolo_new_label_parser.get_cell_numbers_in_row1_12(4,2,dict_prediction)
    if not over_conf_42:
        number42 = None
    form_is_over_confident = verify_form_is_over_confident(form_is_over_confident, over_conf_42)
    logging.info('4,2 is ' + str(number42))
    yolo_index_2_dict.__setitem__(4,str(number42))
    
    number52, over_conf_52 = yolo_new_label_parser.get_cell_numbers_in_row1_12(5,2,dict_prediction)
    if not over_conf_52:
        number52 = None
    form_is_over_confident = verify_form_is_over_confident(form_is_over_confident, over_conf_52)
    logging.info('5,2 is ' + str(number52))
    yolo_index_2_dict.__setitem__(5,str(number52))
    
    number62, over_conf_62 = yolo_new_label_parser.get_cell_numbers_in_row1_12(6,2,dict_prediction)
    if not over_conf_62:
        number62 = None
    form_is_over_confident = verify_form_is_over_confident(form_is_over_confident, over_conf_62)
    logging.info('6,2 is ' + str(number62))
    yolo_index_2_dict.__setitem__(6,str(number62))
    yolo_index_dict.__setitem__(2,yolo_index_2_dict)
    
    #小框 回收項目
    yolo_index_3_dict = {}
    number_s_11, over_conf_s_11 = yolo_new_label_parser.get_cell_numbers_in_row2_6(1,1,dict_prediction)
    if not over_conf_s_11:
        number_s_11 = None
    form_is_over_confident = verify_form_is_over_confident(form_is_over_confident, over_conf_s_11)
    logging.info('小 1,1 is ' + str(number_s_11))
    yolo_index_3_dict.__setitem__(1,str(number_s_11))
    
    number_s_21, over_conf_s_21 = yolo_new_label_parser.get_cell_numbers_in_row2_6(2,1,dict_prediction)
    if not over_conf_s_21:
        number_s_21 = None
    form_is_over_confident = verify_form_is_over_confident(form_is_over_confident, over_conf_s_21)
    logging.info('小 2,1 is ' + str(number_s_21))
    yolo_index_3_dict.__setitem__(2,str(number_s_21))
    
    # 2025.02.26 鮮一CAS破損顆數
    # 有驗證過可以work, 在等物業決定是否要加這個欄位
    #number_s_31, over_conf_s_31 = yolo_new_label_parser.get_cell_numbers_in_row2_6(3,1,dict_prediction)
    #if not over_conf_s_31:
    #    number_s_31 = None
    #form_is_over_confident = verify_form_is_over_confident(form_is_over_confident, over_conf_s_31)
    #logging.info('小 3,1 is ' + str(number_s_31))
    #yolo_index_3_dict.__setitem__(3,str(number_s_31))
    
    yolo_index_3_dict.__setitem__(3,str(0))
    yolo_index_3_dict.__setitem__(4,str(0))
    yolo_index_3_dict.__setitem__(5,str(0))
    yolo_index_3_dict.__setitem__(6,str(0))

    yolo_index_dict.__setitem__(3,yolo_index_3_dict)
    
    logging.info(yolo_index_dict)
    
    value_list_2 = [have_stamp,have_sign,is_no_barcode]
    
    return_value_success = [yolo_index_dict]
    
    return_dict_all_success = [] # 定義一個空列表
    return_dict_all_success = return_value_success+value_list_2
                    
    logging.info('1111111111111qq')
    logging.info(return_dict_all_success)
    
    #####################################################################
   
    Totalresult1=[
        [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,1,number11,1,have_stamp,have_sign,is_no_barcode,DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
        [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,1,number21,2,have_stamp,have_sign,is_no_barcode,DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
        [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,1,number31,3,have_stamp,have_sign,is_no_barcode,DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
        [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,1,number41,4,have_stamp,have_sign,is_no_barcode,DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
        [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,1,number51,5,have_stamp,have_sign,is_no_barcode,DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
        [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,1,number61,6,have_stamp,have_sign,is_no_barcode,DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
        [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,2,number12,1,have_stamp,have_sign,is_no_barcode,DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
        [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,2,number22,2,have_stamp,have_sign,is_no_barcode,DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
        [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,2,number32,3,have_stamp,have_sign,is_no_barcode,DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
        [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,2,number42,4,have_stamp,have_sign,is_no_barcode,DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
        [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,2,number52,5,have_stamp,have_sign,is_no_barcode,DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
        [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,2,number62,6,have_stamp,have_sign,is_no_barcode,DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
        [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,3,number_s_11,1,have_stamp,have_sign,is_no_barcode,DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
        [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,3,number_s_21,2,have_stamp,have_sign,is_no_barcode,DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
        [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,3,0,3,have_stamp,have_sign,is_no_barcode,DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
        [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,3,0,4,have_stamp,have_sign,is_no_barcode,DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
        [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,3,0,5,have_stamp,have_sign,is_no_barcode,DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
        [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,3,0,6,have_stamp,have_sign,is_no_barcode,DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]]]   
    
    #print ("全家配別為"+''+DISTR_DEL_TYPE+''+','+ "轉換為全台配別為"+''+DEL_TYPE+"") ##  測試確認用不需要可以註解掉
    Table1 = pd.DataFrame (Totalresult1,columns = ['ACCEPT_DATE','NO_PREFIX','DISTR_CONFIRM_NO','DISTR_DEL_TYPE','NO_CHECK_NO','FUNC_KIND','QTY','LOCATION','STORE_CHAPTER','RECEIVER','RECEIPT','DC_NO','USERID','UPDATE_TIME','ERR_STATUS','ERR_ID','FUNC_ID'])
    Table1['ACCEPT_DATE']= pd.to_datetime (Table1['ACCEPT_DATE']) ##修改驗收日為DATE格式
    Table1['ACCEPT_DATE']=  Table1['ACCEPT_DATE'].dt.date ##修改驗收日為DATE格式
    Table1['UPDATE_TIME']= pd.to_datetime (Table1['UPDATE_TIME']) ##修改驗收日為DATE格式
    Table1['LOCATION']= Table1['LOCATION'].astype(str) ##修改Location為字串
    logging.info('Table1[QTY]:' + Table1['QTY'].astype(str))
    logging.info('filename: ' + file_name)
    Table1['QTY'] = pd.to_numeric(Table1['QTY'], errors='coerce') # 將 'QTY' 轉換為數字，無法轉換的設為 NaN
    #Table1['QTY']= Table1['QTY'].astype(str).astype(int) ##修改QTY為int格式

    #try:
    #Table1['QTY']= Table1['QTY'].astype(str).astype(int) ##修改QTY為int格式
    #except :
    # ValueError: invalid literal for int() with base 10: 'nostamp'
    # 出現非數值的狀況
    Table1 = Table1[['DC_NO','NO_PREFIX','DISTR_CONFIRM_NO','DISTR_DEL_TYPE','NO_CHECK_NO','ACCEPT_DATE','FUNC_KIND','LOCATION','QTY','RECEIVER','STORE_CHAPTER','RECEIPT','USERID','UPDATE_TIME','ERR_STATUS','ERR_ID','FUNC_ID']] ##修改欄位順序 
    logging.info(Table1)

    #Table1 = Table1.where(pd.notnull(Table1), None)
    #Table1['QTY'] = Table1['QTY'].apply(lambda x: None if pd.isna(x) else x)
    #logging.info('none none none')
    #logging.info(Table1['QTY'])

    if form_is_over_confident and have_stamp=='Y' and have_sign=='Y' and is_no_barcode=='Y':
        logging.info('yolo辨識成功:' + sheepingDate + '_' + SheetNo)
        shutil.copy(filepath_ocr_success +'/'+ file_name, filepath_yolo_success+'/'+ file_name) ## move改為copy 
        shutil.copy(filepath_ocr_success +'/'+ file_name, filepath_yolo_tmp+'/'+file_name) ## 複製一份備份到暫存區
        os.remove(filepath_ocr_success +'/'+ file_name,) ## 刪除舊的檔案 
        return 'YOLO_PARSER_SUCCESS', return_dict_all_success, Table1
    else:
        logging.info('yolo辨識失敗:' + sheepingDate + '_' + SheetNo)
        shutil.copy(filepath_ocr_success +'/'+ file_name, filepath_yolo_fail+'/'+file_name) 
        shutil.copy(filepath_ocr_success +'/'+ file_name, filepath_yolo_tmp+'/'+file_name) ## 複製一份備份到暫存區
        os.remove(filepath_ocr_success +'/'+ file_name,) ## 刪除舊的檔案
        return 'YOLO_PARSER_FAIL' , return_dict_all_success, Table1
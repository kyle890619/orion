import numpy as np 
import pandas as pd 
from operator import itemgetter, attrgetter
import pytesseract
import re
import PIL.Image
import PIL.ImageDraw
from PIL import *
from PIL import ImageEnhance

import datetime
#from PIL import ImageEnhance
#from PIL import 
import shutil
#import cv2
import os
import os.path
import datetime

import logging
import json

## yolo_v7轉v4output 格式
def Yolo_V7_V4_formation(data):
    names_list = []
    confidence_list = []
    xmin_list = []
    ymin_list = []
    for i in range(0,len(data['name'])):
        value = data['name'][i]
        conf = data['confidence'][i]
        xmin = data['xmin'][i] ## 取最小值才能和現行結果match
        ymin = data['ymin'][i] ## 取最小值才能和現行結果match
        names_list.append(value)
        confidence_list.append(conf)
        xmin_list.append(xmin)
        ymin_list.append(ymin)


    names_result = tuple(names_list) ## list轉tuple
    conf_result = tuple(confidence_list) ## list轉tuple
    cordin_tuple = tuple(zip(xmin_list,ymin_list)) ## list轉tuple並按照順序組合XY座標uple

    #print (names_result)
    #print (conf_result)
    yolov7_v4_result = list(zip(names_result, conf_result,cordin_tuple)) ## list轉tuple並按照順序組合三個tuple
    print (yolov7_v4_result)
    return(yolov7_v4_result)


## 因為日期未來會新增，故使用date 函數自動輸出今天日期作為路徑變數名稱，不需要可以再拿掉
#date = datetime.date.today()
#date = str(date)
#date = date.replace('-','') 


## get DC_NO
def DC_NO_FUNC():
    with open("/opt/orion/config.json") as jsonFile:
        data = json.load(jsonFile)
        DC_NO = data['dc_id'] 
    return DC_NO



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
def YOLO_PARSER(sheepingDate,SheetNo,data,fileServerPath):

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
    
    
    ## 取得data 內的字串結果
    ## get strings in data
    
    print (data)


    Stamped_old = []
    Signed_old = []
    Barcode_old = []
    
    Stamped = []
    Signed = []
    Barcode = []

    
    stamp_name = 'stamp'
    nostamp_name = 'nostamp'
    sign_name = 'sign'
    nosign_name = 'nosign'
    barcode_name = 'nobarcode'
    wrongvarcode_name = 'barcode'

    data_list = [item[0] for item in data]

    print (data_list)


    if stamp_name in data_list and nostamp_name in data_list:
        result_1 = False
    elif nostamp_name in data_list:
        result_1 = False
    else:
        result_1 = True

    if result_1 == True:
        Stamped = ['Y']
    else:
        Stamped = ['N']


    if sign_name in data_list and nosign_name in data_list:
        result_2 = False
    elif nosign_name in data_list:
        result_2 = False
    else:
        result_2 = True

    if result_2 == True:
        Signed = ['Y']
    else:
        Signed = ['N']
    
    
    if barcode_name in data_list and wrongvarcode_name in data_list:
        result_3 = False
    elif wrongvarcode_name in data_list:
        result_3 = False
    else:
        result_3 = True

    if result_3 == True:
        Barcode = ['Y']
    else:
        Barcode = ['N']
     
    print (Stamped)
    print (Signed)
    print (Barcode)

    
    three_strings_stamp = []
    three_strings_sign = []
    three_strings_barcode = []

    for i in range(0,len(Stamped)):
        if Stamped[0] == 'Y' :
            three_strings_stamp = ['stamp']
        else:
            Stamped[0] =='N'
            three_strings_stamp = ['nostamp']
     

    for i in range(0,len(Signed)):
        if Signed[0] == 'Y' :
            three_strings_sign =['sign']
        else:
            Signed[0] =='N'
            three_strings_sign =['nosign']
   
    ## 邏輯轉換，沒有條碼時Barcode陣列是Y，同時three_string_barcode 陣列顯示改為nobarcode
    for i in range(0,len(Barcode)):
        if Barcode[0] == 'Y' :
            three_strings_barcode =['nobarcode']
        else: 
            Barcode[0] =='N'
            three_strings_barcode =['barcode']

     

    logging.info('three_strings_here')
    logging.info(three_strings_stamp)
    logging.info(three_strings_sign)
    logging.info(three_strings_barcode)
    #print(three_strings_stamp)
    #print (three_strings_sign)
    #print (three_strings_barcode)

    

    three_string_list = three_strings_stamp + three_strings_sign + three_strings_barcode

    print(three_string_list)
    print ("===================================字串部分處理完畢=========================================")
    
    
    ## 取得座標ＸＹ，辨識結果label，信心值
    
    print ("===================================計算y座標p35和p65=========================================")

    ## get percentile y 
    top_y = []
    for i in range(0,len(data)):
        y = data[i][2][1]
        top_y.append(y)

    aray = np.array(top_y) ## covert list Y_location to array

    percentile_1 = np.percentile(aray,35) ## get p(35) to determined row 1
    percentile_2 = np.percentile(aray,65) ## get p(65) to determine row 2
    #test_sort = np.sort(top_y) 
    
    #print (top_y)
    #print (test_sort)
    #print (percentile_1)
    #print (percentile_2)
    ## get top_x
    top_x = []
    for j in range(0,len(data)):
        x = data[j][2][0]
        top_x.append(x)
    #print (top_x)
    ## get labelresult 
    Label_result = []
    for i in range(0,len(data)):
        result = data[i][0]
        Label_result.append(result)
    #print (Label_result)
 
        
    
    ## 組合辨識結果，座標ＸＹ
    Labelresult_total = list(zip(Label_result, top_x,top_y))
    
    print (len(data))
    
    #data 行數不等於21 -> 認定辨識失敗
    if len(data) != 21:
        
        model_lable_index_result_dic_null = {'1': {1: 'null', 2: 'null', 3: 'null', 4: 'null', 5: 'null', 6: 'null'},'2': {1: 'null', 2: 'null', 3: 'null', 4: 'null', 5: 'null', 6: 'null'},'3': {1: 'null', 2: 'null', 3: 'null', 4: 'null', 5: 'null', 6: 'null'}}
    
    
        result_list_dict_null = model_lable_index_result_dic_null ## build a dict for null result
        
        #key_return_dict_null = ['yolo_index']
        return_value_null = [result_list_dict_null]
        #return_dict_null = dict(zip(key_return_dict_null,return_value_null))

        #prepare result dict -> Stamped[0],Signed[0],Barcode[0]
        #key_list_2 = ['Stamped','Signed','Barcode']
        value_list_2 = [Stamped[0],Signed[0],Barcode[0]]
        #return_dict_2 = dict(zip(key_list_2,value_list_2))

        return_dict_all_null = [] # 定义一个空列表
        return_dict_all_null = return_value_null+value_list_2
 
        Totalresult1_null=[
        [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,Model_index[0],null_value[0],LabelIndex[0],Stamped[0],Signed[0],Barcode[0],DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
        [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,Model_index[0],null_value[0],LabelIndex[1],Stamped[0],Signed[0],Barcode[0],DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
        [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,Model_index[0],null_value[0],LabelIndex[2],Stamped[0],Signed[0],Barcode[0],DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
        [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,Model_index[0],null_value[0],LabelIndex[3],Stamped[0],Signed[0],Barcode[0],DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
        [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,Model_index[0],null_value[0],LabelIndex[4],Stamped[0],Signed[0],Barcode[0],DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
        [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,Model_index[0],null_value[0],LabelIndex[5],Stamped[0],Signed[0],Barcode[0],DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
        [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,Model_index[1],null_value[0],LabelIndex[0],Stamped[0],Signed[0],Barcode[0],DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
        [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,Model_index[1],null_value[0],LabelIndex[1],Stamped[0],Signed[0],Barcode[0],DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
        [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,Model_index[1],null_value[0],LabelIndex[2],Stamped[0],Signed[0],Barcode[0],DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
        [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,Model_index[1],null_value[0],LabelIndex[3],Stamped[0],Signed[0],Barcode[0],DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
        [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,Model_index[1],null_value[0],LabelIndex[4],Stamped[0],Signed[0],Barcode[0],DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
        [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,Model_index[1],null_value[0],LabelIndex[5],Stamped[0],Signed[0],Barcode[0],DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
        [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,Model_index[2],null_value[0],LabelIndex[0],Stamped[0],Signed[0],Barcode[0],DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
        [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,Model_index[2],null_value[0],LabelIndex[1],Stamped[0],Signed[0],Barcode[0],DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
        [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,Model_index[2],null_value[0],LabelIndex[2],Stamped[0],Signed[0],Barcode[0],DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
        [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,Model_index[2],null_value[0],LabelIndex[3],Stamped[0],Signed[0],Barcode[0],DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
        [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,Model_index[2],null_value[0],LabelIndex[4],Stamped[0],Signed[0],Barcode[0],DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
        [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,Model_index[2],null_value[0],LabelIndex[5],Stamped[0],Signed[0],Barcode[0],DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]]]

        Table1 = pd.DataFrame (Totalresult1_null,columns = ['ACCEPT_DATE','NO_PREFIX','DISTR_CONFIRM_NO','DISTR_DEL_TYPE','NO_CHECK_NO','FUNC_KIND','QTY','LOCATION','STORE_CHAPTER','RECEIVER','RECEIPT','DC_NO','USERID','UPDATE_TIME','ERR_STATUS','ERR_ID','FUNC_ID'])

        Table1['ACCEPT_DATE']= pd.to_datetime (Table1['ACCEPT_DATE']) ##修改驗收日為DATE格式
        Table1['ACCEPT_DATE']=  Table1['ACCEPT_DATE'].dt.date ##修改驗收日為DATE格式
        Table1['UPDATE_TIME']= pd.to_datetime (Table1['UPDATE_TIME']) ##修改驗收日為DATE格式
        Table1['LOCATION']= Table1['LOCATION'].astype(str) ##修改Loacation為字串
        #Table1['QTY']= Table1['QTY'].astype(str).astype(int) ##修改QTY為int格式

        Table1 = Table1[['DC_NO','NO_PREFIX','DISTR_CONFIRM_NO','DISTR_DEL_TYPE','NO_CHECK_NO','ACCEPT_DATE','FUNC_KIND','LOCATION','QTY','RECEIVER','STORE_CHAPTER','RECEIPT','USERID','UPDATE_TIME','ERR_STATUS','ERR_ID','FUNC_ID']] ##修改欄位順序 
        print(Table1)
        #Table1_null[['Labelresult_null']]=Table1_null[['Labelresult_null']].astype('str')
        #Totalresult1_null_list=[
        #sheepingDate[0],SheetNo[0],Model_index,result_list_dict_null,Stamped[0],Signed[0],Barcode[0]]

        #Table1_null = pd.DataFrame (Totalresult1_null,columns = ['ShippingDate','SheetNo','Model_index','Labelresult','LabelIndex','Stamped','Signed','Barcode'])
        #Table1_null[['Labelresult_null']]=Table1_null[['Labelresult_null']].astype('str')
        shutil.copy(filepath_ocr_success +'/'+ file_name, filepath_yolo_fail+'/'+file_name) 
        shutil.copy(filepath_ocr_success +'/'+ file_name, filepath_yolo_tmp+'/'+file_name) ## 複製一份備份到暫存區
        os.remove(filepath_ocr_success +'/'+ file_name,) ## 刪除舊的檔案
        
        logging.info('原始數據格式錯誤, 不是21格:' + sheepingDate + '_' + SheetNo)
        return 'YOLO_PARSER_FAIL' , return_dict_all_null ,Table1
    
    ## data 行數等於21 -> 正確結果時
    else:
        ## 先拿掉 three strings 再排序(列表內需要有座標)
        print ("=============篩選前結果=======================")
        print (Labelresult_total)
        
        
        test_result_stamp  = []
        test_result_sign  = []
        test_result_barcode  = []


        for i in range(0,len(Labelresult_total)):
            if Labelresult_total[i][0] in 'stamp' or Labelresult_total[i][0] in 'nostamp':
                test_result_stamp.append(Labelresult_total[i])
            if Labelresult_total[i][0] in 'sign' or Labelresult_total[i][0] in 'nosign':
                test_result_sign.append(Labelresult_total[i])
            if Labelresult_total[i][0] in 'nobarcode' or Labelresult_total[i][0] in 'barcode':
                test_result_barcode.append(Labelresult_total[i])
        
        test_result = test_result_stamp+test_result_sign+test_result_barcode
            
        
        print ("--------------篩選字串的結果-------------------")
        print (test_result)
        
        Labelresult_total_nostrings = [k for k in  Labelresult_total if k not in test_result]
        print("=============篩選掉字串的結果===================")
        print (Labelresult_total_nostrings)
        
           
        y1 = []
        y2 = []
        y3 = []
        
        for i in range(0,len(Labelresult_total_nostrings)):
            if int(Labelresult_total_nostrings[i][2]) <= percentile_1: ## applied p(35) as row1 result 
                y1.append(Labelresult_total_nostrings[i])

            elif  percentile_1 < int(Labelresult_total_nostrings[i][2]) <= percentile_2: ## applied p(35) and p(65) as row1 and row2 result 
                y2.append(Labelresult_total_nostrings[i])

            elif int(Labelresult_total_nostrings[i][2]) >percentile_2:   ##  applied p(65) as row3  
                y3.append(Labelresult_total_nostrings[i])


        y1_sort = sorted(y1, key = itemgetter(1))
        y2_sort = sorted(y2, key = itemgetter(1))
        y3_sort = sorted(y3, key = itemgetter(1))


        y_sort = y1_sort+y2_sort+y3_sort

        Labelresult_df_result = [] ## 最終排序好的結果

        for i in range(0,len(y_sort)):
            value = y_sort[i][0]
            Labelresult_df_result.append(value)


        #print(Labelresult_df_result)
        Labelresult_df = Labelresult_df_result ## Labelresult_df_result 結果寫入Labelresult_df變數，避免後續改動
        print (Labelresult_df)
 
        
        ##手寫數字不等於18筆->失敗
        if len(Labelresult_df_result) != 18:
            model_lable_index_result_dic_null = {'1': {1: 'null', 2: 'null', 3: 'null', 4: 'null', 5: 'null', 6: 'null'},'2': {1: 'null', 2: 'null', 3: 'null', 4: 'null', 5: 'null', 6: 'null'},'3': {1: 'null', 2: 'null', 3: 'null', 4: 'null', 5: 'null', 6: 'null'}}
            result_list_dict_null = model_lable_index_result_dic_null ## build a dict for null result

            #key_return_dict_null = ['yolo_index']
            return_value_null = [result_list_dict_null]
            #return_dict_null = dict(zip(key_return_dict_null,return_value_null))
            #prepare result dict -> Stamped[0],Signed[0],Barcode[0]
            #key_list_2 = ['Stamped','Signed','Barcode']
            value_list_2 = [Stamped[0],Signed[0],Barcode[0]]
            #return_dict_2 = dict(zip(key_list_2,value_list_2))

            return_dict_all_null = [] # 定义一个空列表
            return_dict_all_null = return_value_null+value_list_2

            Totalresult1_null=[
            [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,Model_index[0],null_value[0],LabelIndex[0],Stamped[0],Signed[0],Barcode[0],DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
            [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,Model_index[0],null_value[0],LabelIndex[1],Stamped[0],Signed[0],Barcode[0],DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
            [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,Model_index[0],null_value[0],LabelIndex[2],Stamped[0],Signed[0],Barcode[0],DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
            [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,Model_index[0],null_value[0],LabelIndex[3],Stamped[0],Signed[0],Barcode[0],DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
            [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,Model_index[0],null_value[0],LabelIndex[4],Stamped[0],Signed[0],Barcode[0],DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
            [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,Model_index[0],null_value[0],LabelIndex[5],Stamped[0],Signed[0],Barcode[0],DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
            [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,Model_index[1],null_value[0],LabelIndex[0],Stamped[0],Signed[0],Barcode[0],DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
            [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,Model_index[1],null_value[0],LabelIndex[1],Stamped[0],Signed[0],Barcode[0],DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
            [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,Model_index[1],null_value[0],LabelIndex[2],Stamped[0],Signed[0],Barcode[0],DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
            [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,Model_index[1],null_value[0],LabelIndex[3],Stamped[0],Signed[0],Barcode[0],DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
            [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,Model_index[1],null_value[0],LabelIndex[4],Stamped[0],Signed[0],Barcode[0],DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
            [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,Model_index[1],null_value[0],LabelIndex[5],Stamped[0],Signed[0],Barcode[0],DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
            [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,Model_index[2],null_value[0],LabelIndex[0],Stamped[0],Signed[0],Barcode[0],DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
            [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,Model_index[2],null_value[0],LabelIndex[1],Stamped[0],Signed[0],Barcode[0],DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
            [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,Model_index[2],null_value[0],LabelIndex[2],Stamped[0],Signed[0],Barcode[0],DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
            [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,Model_index[2],null_value[0],LabelIndex[3],Stamped[0],Signed[0],Barcode[0],DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
            [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,Model_index[2],null_value[0],LabelIndex[4],Stamped[0],Signed[0],Barcode[0],DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
            [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,Model_index[2],null_value[0],LabelIndex[5],Stamped[0],Signed[0],Barcode[0],DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]]]

            Table1 = pd.DataFrame (Totalresult1_null,columns = ['ACCEPT_DATE','NO_PREFIX','DISTR_CONFIRM_NO','DISTR_DEL_TYPE','NO_CHECK_NO','FUNC_KIND','QTY','LOCATION','STORE_CHAPTER','RECEIVER','RECEIPT','DC_NO','USERID','UPDATE_TIME','ERR_STATUS','ERR_ID','FUNC_ID'])

            Table1['ACCEPT_DATE']= pd.to_datetime (Table1['ACCEPT_DATE']) ##修改驗收日為DATE格式
            Table1['ACCEPT_DATE']=  Table1['ACCEPT_DATE'].dt.date ##修改驗收日為DATE格式
            Table1['UPDATE_TIME']= pd.to_datetime (Table1['UPDATE_TIME']) ##修改驗收日為DATE格式
            Table1['LOCATION']= Table1['LOCATION'].astype(str) ##修改Loacation為字串
            #Table1['QTY']= Table1['QTY'].astype(str).astype(int) ##修改QTY為int格式

            Table1 = Table1[['DC_NO','NO_PREFIX','DISTR_CONFIRM_NO','DISTR_DEL_TYPE','NO_CHECK_NO','ACCEPT_DATE','FUNC_KIND','LOCATION','QTY','RECEIVER','STORE_CHAPTER','RECEIPT','USERID','UPDATE_TIME','ERR_STATUS','ERR_ID','FUNC_ID']] ##修改欄位順序 
            print(Table1)
            #Table1_null[['Labelresult_null']]=Table1_null[['Labelresult_null']].astype('str')
            #Totalresult1_null_list=[
            #sheepingDate[0],SheetNo[0],Model_index,result_list_dict_null,Stamped[0],Signed[0],Barcode[0]]

            #Table1_null = pd.DataFrame (Totalresult1_null,columns = ['ShippingDate','SheetNo','Model_index','Labelresult','LabelIndex','Stamped','Signed','Barcode'])
            #Table1_null[['Labelresult_null']]=Table1_null[['Labelresult_null']].astype('str')
            shutil.copy(filepath_ocr_success +'/'+ file_name, filepath_yolo_fail+'/'+file_name) 
            shutil.copy(filepath_ocr_success +'/'+ file_name, filepath_yolo_tmp+'/'+file_name) ## 複製一份備份到暫存區
            os.remove(filepath_ocr_success +'/'+ file_name,) ## 刪除舊的檔案

            logging.info('yolo辨識失敗, 不是18格:' + sheepingDate + '_' + SheetNo)
            return 'YOLO_PARSER_FAIL' , return_dict_all_null ,Table1
        
        ##Labelresult_df_result == 18 
        #有other 出現在手寫數字最後四格以外的狀況->要算失敗 
        else:
            if 'other' in Labelresult_df_result[0:14]  or 'Other' in Labelresult_df_result[0:14]:
                model_lable_index_result_dic_null = {'1': {1: 'null', 2: 'null', 3: 'null', 4: 'null', 5: 'null', 6: 'null'},'2': {1: 'null', 2: 'null', 3: 'null', 4: 'null', 5: 'null', 6: 'null'},'3': {1: 'null', 2: 'null', 3: 'null', 4: 'null', 5: 'null', 6: 'null'}}


                result_list_dict_null = model_lable_index_result_dic_null ## build a dict for null result

                #key_return_dict_null = ['yolo_index']
                return_value_null = [result_list_dict_null]
                #return_dict_null = dict(zip(key_return_dict_null,return_value_null))

                #prepare result dict -> Stamped[0],Signed[0],Barcode[0]
                #key_list_2 = ['Stamped','Signed','Barcode']
                value_list_2 = [Stamped[0],Signed[0],Barcode[0]]
                #return_dict_2 = dict(zip(key_list_2,value_list_2))

                return_dict_all_null = [] # 定义一个空列表
                return_dict_all_null = return_value_null+value_list_2

                Totalresult1_null=[
                [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,Model_index[0],null_value[0],LabelIndex[0],Stamped[0],Signed[0],Barcode[0],DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
                [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,Model_index[0],null_value[0],LabelIndex[1],Stamped[0],Signed[0],Barcode[0],DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
                [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,Model_index[0],null_value[0],LabelIndex[2],Stamped[0],Signed[0],Barcode[0],DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
                [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,Model_index[0],null_value[0],LabelIndex[3],Stamped[0],Signed[0],Barcode[0],DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
                [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,Model_index[0],null_value[0],LabelIndex[4],Stamped[0],Signed[0],Barcode[0],DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
                [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,Model_index[0],null_value[0],LabelIndex[5],Stamped[0],Signed[0],Barcode[0],DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
                [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,Model_index[1],null_value[0],LabelIndex[0],Stamped[0],Signed[0],Barcode[0],DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
                [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,Model_index[1],null_value[0],LabelIndex[1],Stamped[0],Signed[0],Barcode[0],DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
                [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,Model_index[1],null_value[0],LabelIndex[2],Stamped[0],Signed[0],Barcode[0],DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
                [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,Model_index[1],null_value[0],LabelIndex[3],Stamped[0],Signed[0],Barcode[0],DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
                [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,Model_index[1],null_value[0],LabelIndex[4],Stamped[0],Signed[0],Barcode[0],DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
                [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,Model_index[1],null_value[0],LabelIndex[5],Stamped[0],Signed[0],Barcode[0],DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
                [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,Model_index[2],null_value[0],LabelIndex[0],Stamped[0],Signed[0],Barcode[0],DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
                [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,Model_index[2],null_value[0],LabelIndex[1],Stamped[0],Signed[0],Barcode[0],DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
                [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,Model_index[2],null_value[0],LabelIndex[2],Stamped[0],Signed[0],Barcode[0],DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
                [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,Model_index[2],null_value[0],LabelIndex[3],Stamped[0],Signed[0],Barcode[0],DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
                [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,Model_index[2],null_value[0],LabelIndex[4],Stamped[0],Signed[0],Barcode[0],DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
                [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,Model_index[2],null_value[0],LabelIndex[5],Stamped[0],Signed[0],Barcode[0],DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]]]

                Table1 = pd.DataFrame (Totalresult1_null,columns = ['ACCEPT_DATE','NO_PREFIX','DISTR_CONFIRM_NO','DISTR_DEL_TYPE','NO_CHECK_NO','FUNC_KIND','QTY','LOCATION','STORE_CHAPTER','RECEIVER','RECEIPT','DC_NO','USERID','UPDATE_TIME','ERR_STATUS','ERR_ID','FUNC_ID'])

                Table1['ACCEPT_DATE']= pd.to_datetime (Table1['ACCEPT_DATE']) ##修改驗收日為DATE格式
                Table1['ACCEPT_DATE']=  Table1['ACCEPT_DATE'].dt.date ##修改驗收日為DATE格式
                Table1['UPDATE_TIME']= pd.to_datetime (Table1['UPDATE_TIME']) ##修改驗收日為DATE格式
                Table1['LOCATION']= Table1['LOCATION'].astype(str) ##修改Loacation為字串
                #Table1['QTY']= Table1['QTY'].astype(str).astype(int) ##修改QTY為int格式

                Table1 = Table1[['DC_NO','NO_PREFIX','DISTR_CONFIRM_NO','DISTR_DEL_TYPE','NO_CHECK_NO','ACCEPT_DATE','FUNC_KIND','LOCATION','QTY','RECEIVER','STORE_CHAPTER','RECEIPT','USERID','UPDATE_TIME','ERR_STATUS','ERR_ID','FUNC_ID']] ##修改欄位順序 
                print(Table1)
                #Table1_null[['Labelresult_null']]=Table1_null[['Labelresult_null']].astype('str')
                #Totalresult1_null_list=[
                #sheepingDate[0],SheetNo[0],Model_index,result_list_dict_null,Stamped[0],Signed[0],Barcode[0]]

                #Table1_null = pd.DataFrame (Totalresult1_null,columns = ['ShippingDate','SheetNo','Model_index','Labelresult','LabelIndex','Stamped','Signed','Barcode'])
                #Table1_null[['Labelresult_null']]=Table1_null[['Labelresult_null']].astype('str')
                shutil.copy(filepath_ocr_success +'/'+ file_name, filepath_yolo_fail+'/'+file_name) 
                shutil.copy(filepath_ocr_success +'/'+ file_name, filepath_yolo_tmp+'/'+file_name) ## 複製一份備份到暫存區
                os.remove(filepath_ocr_success +'/'+ file_name,) ## 刪除舊的檔案

                logging.info('yolo辨識失敗, 溫度四格區域以外有OTHER label:' + sheepingDate + '_' + SheetNo)
                return 'YOLO_PARSER_FAIL' , return_dict_all_null ,Table1

            ## other 在到店溫度那格(最後四格)要改寫成0並判定yolo成功
            elif 'other' in Labelresult_df_result[14:18] or  'Other' in Labelresult_df_result[14:18]:
                Labelresult_df_result[14:18] = ['0','0','0','0'] ## 到店溫度改為0
                Labelresult_df_1 = Labelresult_df_result[0:6]   
                Labelresult_df_2 = Labelresult_df_result[6:12]
                Labelresult_df_3 = Labelresult_df_result[12:18]

                ## {1:v1,2:v2,3:v3,4:v4,5:v5,6:v6}
                label_index_result_1 = dict(zip(LabelIndex,Labelresult_df_1)) 
                label_index_result_2 = dict(zip(LabelIndex,Labelresult_df_2))
                label_index_result_3 = dict(zip(LabelIndex,Labelresult_df_3))


                ##{1:{1:v1,2:v2,3:v3,4:v4,5:v5,6:v6}}
                model_label_index_result_1 = {Model_index[0]:label_index_result_1}
                model_label_index_result_2 = {Model_index[1]:label_index_result_2}
                model_label_index_result_3 = {Model_index[2]:label_index_result_3}

                ##組合三個dict
                model_lable_index_result_dic = {}
                model_lable_index_result_dic.update(model_label_index_result_1)
                model_lable_index_result_dic.update(model_label_index_result_2)
                model_lable_index_result_dic.update(model_label_index_result_3)

                #print (model_lable_index_result_dic)


                result_list_dict_success = model_lable_index_result_dic ## build a dict for success result 

                ## 組合輸出的列表，同時把對應的字典包在裡頭
                ##prepare result dict -> sheepingDate','SheetNo -> for null
                #key_list = ['sheepingDate','SheetNo','yolo_index']
                #value_list =[sheepingDate,SheetNo,result_list_dict_null]

                ##prepare result dict -> sheepingDate','SheetNo -> for success
                ##key_list_success = ['sheepingDate','SheetNo','yolo_index']
                #value_list_success =[sheepingDate,SheetNo,]
                #key_return_dict_success = ['yolo_index']
                return_value_success = [result_list_dict_success]
                #return_dict_success = dict(zip(key_return_dict_success,return_value_success))
                #print (return_dict_success)


                #prepare result dict -> Stamped[0],Signed[0],Barcode[0]
                #key_list_2 = ['Stamped','Signed','Barcode']
                value_list_2 = [Stamped[0],Signed[0],Barcode[0]]
                #return_dict_2 = dict(zip(key_list_2,value_list_2)) ## stamp,sign,barcode


                return_dict_all_success = [] # 定义一个空列表
                return_dict_all_success = return_value_success+value_list_2
                # return_dict_all_success = return_dict_all_success
                #print (return_dict_all_success)

                ## 判斷最終是否成功失敗
                ## df 
                #logging.info('print Labelresult_df')
                #logging.info(Labelresult_df)
                Totalresult1=[
                    [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,Model_index[0],Labelresult_df[0],LabelIndex[0],Stamped[0],Signed[0],Barcode[0],DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
                    [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,Model_index[0],Labelresult_df[1],LabelIndex[1],Stamped[0],Signed[0],Barcode[0],DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
                    [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,Model_index[0],Labelresult_df[2],LabelIndex[2],Stamped[0],Signed[0],Barcode[0],DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
                    [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,Model_index[0],Labelresult_df[3],LabelIndex[3],Stamped[0],Signed[0],Barcode[0],DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
                    [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,Model_index[0],Labelresult_df[4],LabelIndex[4],Stamped[0],Signed[0],Barcode[0],DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
                    [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,Model_index[0],Labelresult_df[5],LabelIndex[5],Stamped[0],Signed[0],Barcode[0],DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
                    [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,Model_index[1],Labelresult_df[6],LabelIndex[0],Stamped[0],Signed[0],Barcode[0],DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
                    [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,Model_index[1],Labelresult_df[7],LabelIndex[1],Stamped[0],Signed[0],Barcode[0],DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
                    [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,Model_index[1],Labelresult_df[8],LabelIndex[2],Stamped[0],Signed[0],Barcode[0],DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
                    [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,Model_index[1],Labelresult_df[9],LabelIndex[3],Stamped[0],Signed[0],Barcode[0],DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
                    [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,Model_index[1],Labelresult_df[10],LabelIndex[4],Stamped[0],Signed[0],Barcode[0],DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
                    [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,Model_index[1],Labelresult_df[11],LabelIndex[5],Stamped[0],Signed[0],Barcode[0],DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
                    [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,Model_index[2],Labelresult_df[12],LabelIndex[0],Stamped[0],Signed[0],Barcode[0],DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
                    [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,Model_index[2],Labelresult_df[13],LabelIndex[1],Stamped[0],Signed[0],Barcode[0],DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
                    [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,Model_index[2],Labelresult_df[14],LabelIndex[2],Stamped[0],Signed[0],Barcode[0],DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
                    [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,Model_index[2],Labelresult_df[15],LabelIndex[3],Stamped[0],Signed[0],Barcode[0],DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
                    [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,Model_index[2],Labelresult_df[16],LabelIndex[4],Stamped[0],Signed[0],Barcode[0],DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
                    [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,Model_index[2],Labelresult_df[17],LabelIndex[5],Stamped[0],Signed[0],Barcode[0],DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]]]

                #print ("全家配別為"+''+DISTR_DEL_TYPE+''+','+ "轉換為全台配別為"+''+DEL_TYPE+"") ## 測試確認用不需要可以註解掉
                Table1 = pd.DataFrame (Totalresult1,columns = ['ACCEPT_DATE','NO_PREFIX','DISTR_CONFIRM_NO','DISTR_DEL_TYPE','NO_CHECK_NO','FUNC_KIND','QTY','LOCATION','STORE_CHAPTER','RECEIVER','RECEIPT','DC_NO','USERID','UPDATE_TIME','ERR_STATUS','ERR_ID','FUNC_ID'])
                Table1['ACCEPT_DATE']= pd.to_datetime (Table1['ACCEPT_DATE']) ##修改驗收日為DATE格式
                Table1['ACCEPT_DATE']=  Table1['ACCEPT_DATE'].dt.date ##修改驗收日為DATE格式
                Table1['UPDATE_TIME']= pd.to_datetime (Table1['UPDATE_TIME']) ##修改驗收日為DATE格式
                Table1['LOCATION']= Table1['LOCATION'].astype(str) ##修改Location為字串
                logging.info('Table1[QTY]:' + Table1['QTY'].astype(str))
                logging.info('filename: ' + file_name)
                Table1['QTY']= Table1['QTY'].astype(str).astype(int) ##修改QTY為int格式
                #try:
                    #Table1['QTY']= Table1['QTY'].astype(str).astype(int) ##修改QTY為int格式
                #except :
                    # ValueError: invalid literal for int() with base 10: 'nostamp'
                    # 出現非數值的狀況
                Table1 = Table1[['DC_NO','NO_PREFIX','DISTR_CONFIRM_NO','DISTR_DEL_TYPE','NO_CHECK_NO','ACCEPT_DATE','FUNC_KIND','LOCATION','QTY','RECEIVER','STORE_CHAPTER','RECEIPT','USERID','UPDATE_TIME','ERR_STATUS','ERR_ID','FUNC_ID']] ##修改欄位順序 
                print(Table1)

                #Totalresult1_success_list= [
                #sheepingDate[0],SheetNo[0],Model_index,result_list_dict_success,Stamped[0],Signed[0],Barcode[0]]

                #Table1 = pd.DataFrame (Totalresult1,columns = ['ShippingDate','SheetNo','Model_index','Labelresult','LabelIndex','Stamped','Signed','Barcode'])
                #Table1[['Labelresult']]=Table1[['Labelresult']].astype('int')
                #Table1['Labelresult']=Table1['Labelresult'].astype(int)
                shutil.copy(filepath_ocr_success +'/'+ file_name, filepath_yolo_success+'/'+ file_name) ## move改為copy 
                shutil.copy(filepath_ocr_success +'/'+ file_name, filepath_yolo_tmp+'/'+file_name) ## 複製一份備份到暫存區
                os.remove(filepath_ocr_success +'/'+ file_name,) ## 刪除舊的檔案
                logging.info('yolo辨識成功:' + sheepingDate + '_' + SheetNo)
                return 'YOLO_PARSER_SUCCESS', return_dict_all_success, Table1
                

           
            ## 手寫等於18且沒有OTHER在最後四格的情況下
            else:
                ##簽名，蓋章，條碼全部Y才算成功，其中一個異常就移到FAIL            
                if Stamped[0] == 'Y' or Signed[0] == 'Y' or Barcode[0] == 'Y' : 
                     ## 完全正確之結果
                    #[v1,v2,v3,v4,v5,v6]
                    Labelresult_df_result[14:18] = ['0','0','0','0'] ## 回收項目後面四格都改為0
                    Labelresult_df_1 = Labelresult_df_result[0:6]   
                    Labelresult_df_2 = Labelresult_df_result[6:12]
                    Labelresult_df_3 = Labelresult_df_result[12:18]

                    ## {1:v1,2:v2,3:v3,4:v4,5:v5,6:v6}
                    label_index_result_1 = dict(zip(LabelIndex,Labelresult_df_1)) 
                    label_index_result_2 = dict(zip(LabelIndex,Labelresult_df_2))
                    label_index_result_3 = dict(zip(LabelIndex,Labelresult_df_3))


                    ##{1:{1:v1,2:v2,3:v3,4:v4,5:v5,6:v6}}
                    model_label_index_result_1 = {Model_index[0]:label_index_result_1}
                    model_label_index_result_2 = {Model_index[1]:label_index_result_2}
                    model_label_index_result_3 = {Model_index[2]:label_index_result_3}

                    ##組合三個dict
                    model_lable_index_result_dic = {}
                    model_lable_index_result_dic.update(model_label_index_result_1)
                    model_lable_index_result_dic.update(model_label_index_result_2)
                    model_lable_index_result_dic.update(model_label_index_result_3)

                    #print (model_lable_index_result_dic)


                    result_list_dict_success = model_lable_index_result_dic ## build a dict for success result 

                    ## 組合輸出的列表，同時把對應的字典包在裡頭
                    ##prepare result dict -> sheepingDate','SheetNo -> for null
                    #key_list = ['sheepingDate','SheetNo','yolo_index']
                    #value_list =[sheepingDate,SheetNo,result_list_dict_null]

                    ##prepare result dict -> sheepingDate','SheetNo -> for success
                    ##key_list_success = ['sheepingDate','SheetNo','yolo_index']
                    #value_list_success =[sheepingDate,SheetNo,]
                    #key_return_dict_success = ['yolo_index']
                    return_value_success = [result_list_dict_success]
                    #return_dict_success = dict(zip(key_return_dict_success,return_value_success))
                    #print (return_dict_success)


                    #prepare result dict -> Stamped[0],Signed[0],Barcode[0]
                    #key_list_2 = ['Stamped','Signed','Barcode']
                    value_list_2 = [Stamped[0],Signed[0],Barcode[0]]
                    #return_dict_2 = dict(zip(key_list_2,value_list_2)) ## stamp,sign,barcode


                    return_dict_all_success = [] # 定义一个空列表
                    return_dict_all_success = return_value_success+value_list_2
                    # return_dict_all_success = return_dict_all_success
                    #print (return_dict_all_success)

                    ## 判斷最終是否成功失敗
                    ## df 
                    #logging.info('print Labelresult_df')
                    #logging.info(Labelresult_df)
                    Totalresult1=[
                        [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,Model_index[0],Labelresult_df[0],LabelIndex[0],Stamped[0],Signed[0],Barcode[0],DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
                        [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,Model_index[0],Labelresult_df[1],LabelIndex[1],Stamped[0],Signed[0],Barcode[0],DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
                        [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,Model_index[0],Labelresult_df[2],LabelIndex[2],Stamped[0],Signed[0],Barcode[0],DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
                        [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,Model_index[0],Labelresult_df[3],LabelIndex[3],Stamped[0],Signed[0],Barcode[0],DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
                        [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,Model_index[0],Labelresult_df[4],LabelIndex[4],Stamped[0],Signed[0],Barcode[0],DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
                        [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,Model_index[0],Labelresult_df[5],LabelIndex[5],Stamped[0],Signed[0],Barcode[0],DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
                        [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,Model_index[1],Labelresult_df[6],LabelIndex[0],Stamped[0],Signed[0],Barcode[0],DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
                        [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,Model_index[1],Labelresult_df[7],LabelIndex[1],Stamped[0],Signed[0],Barcode[0],DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
                        [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,Model_index[1],Labelresult_df[8],LabelIndex[2],Stamped[0],Signed[0],Barcode[0],DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
                        [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,Model_index[1],Labelresult_df[9],LabelIndex[3],Stamped[0],Signed[0],Barcode[0],DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
                        [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,Model_index[1],Labelresult_df[10],LabelIndex[4],Stamped[0],Signed[0],Barcode[0],DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
                        [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,Model_index[1],Labelresult_df[11],LabelIndex[5],Stamped[0],Signed[0],Barcode[0],DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
                        [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,Model_index[2],Labelresult_df[12],LabelIndex[0],Stamped[0],Signed[0],Barcode[0],DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
                        [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,Model_index[2],Labelresult_df[13],LabelIndex[1],Stamped[0],Signed[0],Barcode[0],DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
                        [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,Model_index[2],Labelresult_df[14],LabelIndex[2],Stamped[0],Signed[0],Barcode[0],DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
                        [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,Model_index[2],Labelresult_df[15],LabelIndex[3],Stamped[0],Signed[0],Barcode[0],DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
                        [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,Model_index[2],Labelresult_df[16],LabelIndex[4],Stamped[0],Signed[0],Barcode[0],DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
                        [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,Model_index[2],Labelresult_df[17],LabelIndex[5],Stamped[0],Signed[0],Barcode[0],DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]]]

                    #print ("全家配別為"+''+DISTR_DEL_TYPE+''+','+ "轉換為全台配別為"+''+DEL_TYPE+"") ## 測試確認用不需要可以註解掉
                    Table1 = pd.DataFrame (Totalresult1,columns = ['ACCEPT_DATE','NO_PREFIX','DISTR_CONFIRM_NO','DISTR_DEL_TYPE','NO_CHECK_NO','FUNC_KIND','QTY','LOCATION','STORE_CHAPTER','RECEIVER','RECEIPT','DC_NO','USERID','UPDATE_TIME','ERR_STATUS','ERR_ID','FUNC_ID'])
                    Table1['ACCEPT_DATE']= pd.to_datetime (Table1['ACCEPT_DATE']) ##修改驗收日為DATE格式
                    Table1['ACCEPT_DATE']=  Table1['ACCEPT_DATE'].dt.date ##修改驗收日為DATE格式
                    Table1['UPDATE_TIME']= pd.to_datetime (Table1['UPDATE_TIME']) ##修改驗收日為DATE格式
                    Table1['LOCATION']= Table1['LOCATION'].astype(str) ##修改Location為字串
                    logging.info('Table1[QTY]:' + Table1['QTY'].astype(str))
                    logging.info('filename: ' + file_name)
                    Table1['QTY']= Table1['QTY'].astype(str).astype(int) ##修改QTY為int格式
                    #try:
                        #Table1['QTY']= Table1['QTY'].astype(str).astype(int) ##修改QTY為int格式
                    #except :
                        # ValueError: invalid literal for int() with base 10: 'nostamp'
                        # 出現非數值的狀況
                    Table1 = Table1[['DC_NO','NO_PREFIX','DISTR_CONFIRM_NO','DISTR_DEL_TYPE','NO_CHECK_NO','ACCEPT_DATE','FUNC_KIND','LOCATION','QTY','RECEIVER','STORE_CHAPTER','RECEIPT','USERID','UPDATE_TIME','ERR_STATUS','ERR_ID','FUNC_ID']] ##修改欄位順序 
                    print(Table1)

                    #Totalresult1_success_list= [
                    #sheepingDate[0],SheetNo[0],Model_index,result_list_dict_success,Stamped[0],Signed[0],Barcode[0]]

                    #Table1 = pd.DataFrame (Totalresult1,columns = ['ShippingDate','SheetNo','Model_index','Labelresult','LabelIndex','Stamped','Signed','Barcode'])
                    #Table1[['Labelresult']]=Table1[['Labelresult']].astype('int')
                    #Table1['Labelresult']=Table1['Labelresult'].astype(int)
                    shutil.copy(filepath_ocr_success +'/'+ file_name, filepath_yolo_success+'/'+ file_name) ## move改為copy 
                    shutil.copy(filepath_ocr_success +'/'+ file_name, filepath_yolo_tmp+'/'+file_name) ## 複製一份備份到暫存區
                    os.remove(filepath_ocr_success +'/'+ file_name,) ## 刪除舊的檔案
                    logging.info('yolo辨識成功:' + sheepingDate + '_' + SheetNo)
                    return 'YOLO_PARSER_SUCCESS', return_dict_all_success, Table1
                else:
                    ## 沒有店章/簽名/拿到店舖聯資料夾(算失敗但手寫數值不是null)->但一就會寫入db           
                    #[v1,v2,v3,v4,v5,v6]
                    Labelresult_df_result[14:18] = ['0','0','0','0'] ## 回收項目後面四格都改為0
                    Labelresult_df_1 = Labelresult_df_result[0:6]   
                    Labelresult_df_2 = Labelresult_df_result[6:12]
                    Labelresult_df_3 = Labelresult_df_result[12:18]

                    ## {1:v1,2:v2,3:v3,4:v4,5:v5,6:v6}
                    label_index_result_1 = dict(zip(LabelIndex,Labelresult_df_1)) 
                    label_index_result_2 = dict(zip(LabelIndex,Labelresult_df_2))
                    label_index_result_3 = dict(zip(LabelIndex,Labelresult_df_3))


                    ##{1:{1:v1,2:v2,3:v3,4:v4,5:v5,6:v6}}
                    model_label_index_result_1 = {Model_index[0]:label_index_result_1}
                    model_label_index_result_2 = {Model_index[1]:label_index_result_2}
                    model_label_index_result_3 = {Model_index[2]:label_index_result_3}

                    ##組合三個dict
                    model_lable_index_result_dic = {}
                    model_lable_index_result_dic.update(model_label_index_result_1)
                    model_lable_index_result_dic.update(model_label_index_result_2)
                    model_lable_index_result_dic.update(model_label_index_result_3)

                    #print (model_lable_index_result_dic)


                    result_list_dict_success = model_lable_index_result_dic ## build a dict for success result 

                    ## 組合輸出的列表，同時把對應的字典包在裡頭
                    ##prepare result dict -> sheepingDate','SheetNo -> for null
                    #key_list = ['sheepingDate','SheetNo','yolo_index']
                    #value_list =[sheepingDate,SheetNo,result_list_dict_null]

                    ##prepare result dict -> sheepingDate','SheetNo -> for success
                    ##key_list_success = ['sheepingDate','SheetNo','yolo_index']
                    #value_list_success =[sheepingDate,SheetNo,]
                    #key_return_dict_success = ['yolo_index']
                    return_value_success = [result_list_dict_success]
                    #return_dict_success = dict(zip(key_return_dict_success,return_value_success))
                    #print (return_dict_success)


                    #prepare result dict -> Stamped[0],Signed[0],Barcode[0]
                    #key_list_2 = ['Stamped','Signed','Barcode']
                    value_list_2 = [Stamped[0],Signed[0],Barcode[0]]
                    #return_dict_2 = dict(zip(key_list_2,value_list_2)) ## stamp,sign,barcode


                    return_dict_all_success = [] # 定义一个空列表
                    return_dict_all_success = return_value_success+value_list_2
                    # return_dict_all_success = return_dict_all_success
                    #print (return_dict_all_success)

                    ## 判斷最終是否成功失敗
                    ## df 
                    #logging.info('print Labelresult_df')
                    #logging.info(Labelresult_df)
                    Totalresult1=[
                        [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,Model_index[0],Labelresult_df[0],LabelIndex[0],Stamped[0],Signed[0],Barcode[0],DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
                        [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,Model_index[0],Labelresult_df[1],LabelIndex[1],Stamped[0],Signed[0],Barcode[0],DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
                        [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,Model_index[0],Labelresult_df[2],LabelIndex[2],Stamped[0],Signed[0],Barcode[0],DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
                        [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,Model_index[0],Labelresult_df[3],LabelIndex[3],Stamped[0],Signed[0],Barcode[0],DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
                        [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,Model_index[0],Labelresult_df[4],LabelIndex[4],Stamped[0],Signed[0],Barcode[0],DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
                        [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,Model_index[0],Labelresult_df[5],LabelIndex[5],Stamped[0],Signed[0],Barcode[0],DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
                        [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,Model_index[1],Labelresult_df[6],LabelIndex[0],Stamped[0],Signed[0],Barcode[0],DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
                        [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,Model_index[1],Labelresult_df[7],LabelIndex[1],Stamped[0],Signed[0],Barcode[0],DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
                        [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,Model_index[1],Labelresult_df[8],LabelIndex[2],Stamped[0],Signed[0],Barcode[0],DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
                        [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,Model_index[1],Labelresult_df[9],LabelIndex[3],Stamped[0],Signed[0],Barcode[0],DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
                        [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,Model_index[1],Labelresult_df[10],LabelIndex[4],Stamped[0],Signed[0],Barcode[0],DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
                        [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,Model_index[1],Labelresult_df[11],LabelIndex[5],Stamped[0],Signed[0],Barcode[0],DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
                        [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,Model_index[2],Labelresult_df[12],LabelIndex[0],Stamped[0],Signed[0],Barcode[0],DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
                        [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,Model_index[2],Labelresult_df[13],LabelIndex[1],Stamped[0],Signed[0],Barcode[0],DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
                        [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,Model_index[2],Labelresult_df[14],LabelIndex[2],Stamped[0],Signed[0],Barcode[0],DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
                        [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,Model_index[2],Labelresult_df[15],LabelIndex[3],Stamped[0],Signed[0],Barcode[0],DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
                        [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,Model_index[2],Labelresult_df[16],LabelIndex[4],Stamped[0],Signed[0],Barcode[0],DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]],
                        [sheepingDate,NO_PREFIX,DISTR_CONFIRM_NO,DEL_TYPE,NO_CHECK_NO,Model_index[2],Labelresult_df[17],LabelIndex[5],Stamped[0],Signed[0],Barcode[0],DC_NO[0],USER_ID[0],loc_dt_format,ERR_STATUS[0],ERR_ID[0],FUNC_ID[0]]]

                    #print ("全家配別為"+''+DISTR_DEL_TYPE+''+','+ "轉換為全台配別為"+''+DEL_TYPE+"") ## 測試確認用不需要可以註解掉
                    Table1 = pd.DataFrame (Totalresult1,columns = ['ACCEPT_DATE','NO_PREFIX','DISTR_CONFIRM_NO','DISTR_DEL_TYPE','NO_CHECK_NO','FUNC_KIND','QTY','LOCATION','STORE_CHAPTER','RECEIVER','RECEIPT','DC_NO','USERID','UPDATE_TIME','ERR_STATUS','ERR_ID','FUNC_ID'])
                    Table1['ACCEPT_DATE']= pd.to_datetime (Table1['ACCEPT_DATE']) ##修改驗收日為DATE格式
                    Table1['ACCEPT_DATE']=  Table1['ACCEPT_DATE'].dt.date ##修改驗收日為DATE格式
                    Table1['UPDATE_TIME']= pd.to_datetime (Table1['UPDATE_TIME']) ##修改驗收日為DATE格式
                    Table1['LOCATION']= Table1['LOCATION'].astype(str) ##修改Location為字串
                    logging.info('Table1[QTY]:' + Table1['QTY'].astype(str))
                    logging.info('filename: ' + file_name)
                    Table1['QTY']= Table1['QTY'].astype(str).astype(int) ##修改QTY為int格式
                    #try:
                        #Table1['QTY']= Table1['QTY'].astype(str).astype(int) ##修改QTY為int格式
                    #except :
                        # ValueError: invalid literal for int() with base 10: 'nostamp'
                        # 出現非數值的狀況
                    Table1 = Table1[['DC_NO','NO_PREFIX','DISTR_CONFIRM_NO','DISTR_DEL_TYPE','NO_CHECK_NO','ACCEPT_DATE','FUNC_KIND','LOCATION','QTY','RECEIVER','STORE_CHAPTER','RECEIPT','USERID','UPDATE_TIME','ERR_STATUS','ERR_ID','FUNC_ID']] ##修改欄位順序 
                    print(Table1)

                    #Totalresult1_success_list= [
                    #sheepingDate[0],SheetNo[0],Model_index,result_list_dict_success,Stamped[0],Signed[0],Barcode[0]]

                    #Table1 = pd.DataFrame (Totalresult1,columns = ['ShippingDate','SheetNo','Model_index','Labelresult','LabelIndex','Stamped','Signed','Barcode'])
                    #Table1[['Labelresult']]=Table1[['Labelresult']].astype('int')
                    #Table1['Labelresult']=Table1['Labelresult'].astype(int)
                    shutil.copy(filepath_ocr_success +'/'+ file_name, filepath_yolo_fail+'/'+ file_name) ## move改為copy 
                    shutil.copy(filepath_ocr_success +'/'+ file_name, filepath_yolo_tmp+'/'+file_name) ## 複製一份備份到暫存區
                    os.remove(filepath_ocr_success +'/'+ file_name,) ## 刪除舊的檔案
                    logging.info('yolo辨識失敗,存在未簽名/店章/店舖聯:' + sheepingDate + '_' + SheetNo)
                    return 'YOLO_PARSER_FAIL', return_dict_all_success, Table1

#####################################
# 新版標註方法的parser
# 新版標註方法是以每個數字各自標註
#
# create date: 2023/07/10
#####################################

#確認是否蓋章
#需要做例外處理
def check_stamp(dict_prediction):
    try:
        form_name_dict = dict_prediction.get('name')
    
        for key in form_name_dict:
            #print(key, form_name[key])
            if form_name_dict[key]=='stamp':
                return 'Y'
        return 'N'        
    except:
        return 'N'

#確認是否簽名
#需要做例外處理
def check_sign(dict_prediction):
    try:
        form_name_dict = dict_prediction.get('name')

        for key in form_name_dict:
            #print(key, form_name[key])
            if form_name_dict[key]=='sign':
                return 'Y'
        return 'N'        
    except:
        return 'N'

#確認是否 "沒有barcode"
# Y: 沒有barcode, 表示拿到物流聯, 被視為 success
# N: 有barcode, 表示拿到店舖聯, 被視為fail
#需要做例外處理
def check_barcode(dict_prediction):
    try:    
        form_name_dict = dict_prediction.get('name')
    
        for key in form_name_dict:
            #print(key, form_name[key])
            if form_name_dict[key]=='barcode':
                return 'N'
        return 'Y'        
    except:
        return 'Y'


#取得大框12格的左上右下的點
def get_row1_12_frame(dict_prediction):
    form_xmin = dict_prediction.get('xmin')
    form_ymin = dict_prediction.get('ymin')
    form_xmax = dict_prediction.get('xmax')
    form_ymax = dict_prediction.get('ymax')
    
    form_name = dict_prediction.get('name')
    #print(form_name)
    for key in form_name:
        #print(key, form_name[key])
        if form_name[key]=='row1_12':
            return form_xmin[key],form_ymin[key],form_xmax[key],form_ymax[key]
    
    return None
    


#取得大框每一小格的左上右下的點
def get_cell_x_cooridates(index_x, index_y, row12_xmin, row12_ymin, row12_xmax, row12_ymax):
    #index_x與 index_y表示第幾格, 例如1,1表示第一格, 1,2表示第二格, 2,1表示第七格
    
    x_cell_width = (row12_xmax-row12_xmin)/6
    
    cell_xmin = row12_xmin + (index_x-1)*x_cell_width
    cell_xmax = row12_xmin + x_cell_width + (index_x-1)*x_cell_width
    #print('cell_xmax', cell_xmax)
    
    y_cell_heigh = (row12_ymax-row12_ymin)/2
    cell_ymin = row12_ymin + (index_y-1)*y_cell_heigh
    cell_ymax = row12_ymin + y_cell_heigh + (index_y-1)*y_cell_heigh  
    #print('cell_ymax', cell_ymax)
    
    return cell_xmin,cell_xmax,cell_ymin,cell_ymax
    


#取得每一格裡所包含的數字
def get_numbers_in_the_frame(cell_xmin,cell_xmax,cell_ymin,cell_ymax, dict_prediction): 
    candidate_list = []    
    form_name_cell = dict_prediction.get('name')
    
    over_confident = True
    
    for key in form_name_cell:
        if form_name_cell[key] in ['0','1','2','3','4','5','6','7','8','9']:
            #print("key:", key, ",value:",form_name_cell[key])
            
            #取得找出來的數字的左上右下的點
            form_xmin = dict_prediction.get('xmin')
            form_ymin = dict_prediction.get('ymin')
            form_xmax = dict_prediction.get('xmax')
            form_ymax = dict_prediction.get('ymax')
            cell_confidence = dict_prediction.get('confidence')[key]
            dig_xmin = form_xmin[key]
            dig_ymin = form_ymin[key]
            dig_xmax = form_xmax[key]
            dig_ymax = form_ymax[key]
            
            #計算找出來的數字的中點
            dig_x_center = dig_xmin+((dig_xmax-dig_xmin)/2)   
            dig_y_center = dig_ymin+((dig_ymax-dig_ymin)/2)

            #確認這個數字是否在第N格的範圍
            is_in_x =  False
            if dig_x_center>cell_xmin and dig_x_center<cell_xmax:
                is_in_x = True 
                  
            is_in_y =  False
            if dig_y_center>cell_ymin and dig_y_center<cell_ymax:
                is_in_y = True    

            if is_in_x and is_in_y:
                #numbers.append(form_name_cell[key])
                candicate_number_dict = {
                    'value':form_name_cell[key], 
                    'center_point_x':dig_x_center,
                    'dig_xmin':dig_xmin,
                    'dig_ymin':dig_ymin,
                    'dig_xmax':dig_xmax,
                    'dig_ymax':dig_ymax,
                }
                candidate_list.append(candicate_number_dict)
                #print('the digit:', form_name_cell[key], ' is in cell x')
                
                ############################################
                # 判斷格子辨識出來的數值的信心程度是否小於設定值
                ############################################
                if over_confident:
                    if cell_confidence<0.7:
                        over_confident = False                 
    
    #處理格子裡數字的左右邊
    sorted_list = sorted(candidate_list, key=lambda x:x['center_point_x'])
    #print(sorted_list)

    is_overlapping = check_overlapping(sorted_list)
    if is_overlapping:
        over_confident = False 

    numbers = []  
    for cadidate_number in sorted_list:
        numbers.append(cadidate_number['value'])
    
    number_int = 0 # 用來回傳數值, 例如 9, 18, 23
    if len(numbers)==0:
        pass
    else:
        number_strings = [str(num) for num in numbers]
        number_concatenated = ''.join(number_strings)
        number_int = int(number_concatenated)
   

    return number_int, over_confident     
     
#取得大框格子裡的數字
#需要做例外處理
#
#參數
#  - int, 水平(x)格數的位置
#  - int, 垂直(y)格數的位置
#  - dictionay, YOLOv7的辨識結果
#
#reture 
#  - 格子裡的數字, 例如 1或5或18
#  - 是否超過設定的信心程度(Boolean)
def get_cell_numbers_in_row1_12(index_x, index_y, dict_prediction):
    try:
        #先取得大框的左上右下的點
        row12_xmin,row12_ymin,row12_xmax,row12_ymax = get_row1_12_frame(dict_prediction)
        #print('xmin',row12_xmin)
        #print('ymin',row12_ymin)
        #print('xmax',row12_xmax)
        #print('ymax',row12_ymax)
    
        #取得格子的左上右下的點
        cell_xmin,cell_xmax,cell_ymin,cell_ymax = get_cell_x_cooridates(index_x,index_y, row12_xmin,row12_ymin,row12_xmax,row12_ymax)
    
        #判斷是數字的辨識結果是否在第x格
        number, over_confident = get_numbers_in_the_frame(cell_xmin,cell_xmax,cell_ymin,cell_ymax, dict_prediction)
        
        return number, over_confident
    except Exception as ex:
        print(ex)
        return 0,False


#############
# 以下是小框
#############

    
#取得小框6格的左上右下的點
def get_row2_6_frame(dict_prediction):
    form_xmin = dict_prediction.get('xmin')
    form_ymin = dict_prediction.get('ymin')
    form_xmax = dict_prediction.get('xmax')
    form_ymax = dict_prediction.get('ymax')
    
    form_name = dict_prediction.get('name')
    #print(form_name)
    for key in form_name:
        #print(key, form_name[key])
        if form_name[key]=='row2_6':
            return form_xmin[key],form_ymin[key],form_xmax[key],form_ymax[key]
    
    return None    
    
#取得小框每一小格的左上右下的點
def get_cell_x_cooridates_in_row2_6(index_x, index_y, row6_xmin, row6_ymin, row6_xmax, row6_ymax):
    #index_x與 index_y表示第幾格, 例如1,1表示第一格, 1,2表示第二格, 2,1表示第七格
    
    x_cell_width = (row6_xmax-row6_xmin)/6
    
    cell_xmin = row6_xmin + (index_x-1)*x_cell_width
    cell_xmax = row6_xmin + x_cell_width + (index_x-1)*x_cell_width
    #print('cell_xmax', cell_xmax)
    
    cell_ymin = row6_ymin
    cell_ymax = row6_ymax
    #print('cell_ymax', cell_ymax)
    
    return cell_xmin,cell_xmax,cell_ymin,cell_ymax    
    
#取得小框格子裡的數字
#需要做例外處理
#
#參數
#  - int, 水平(x)格數的位置
#  - int, 垂直(y)格數的位置
#  - dictionay, YOLOv7的辨識結果
#
#reture 
#  - 格子裡的數字, 例如 1或5或18
#  - 是否超過設定的信心程度(Boolean)
def get_cell_numbers_in_row2_6(index_x, index_y, dict_prediction):
    try:
        #先取得小框的左上右下的點
        row6_xmin,row6_ymin,row6_xmax,row6_ymax = get_row2_6_frame(dict_prediction)
    
        #取得格子的左上右下的點
        cell_xmin,cell_xmax,cell_ymin,cell_ymax = get_cell_x_cooridates_in_row2_6(index_x,index_y, row6_xmin,row6_ymin,row6_xmax,row6_ymax)
    
        #判斷是數字的辨識結果是否在第x格
        number,over_confident = get_numbers_in_the_frame(cell_xmin,cell_xmax,cell_ymin,cell_ymax, dict_prediction)
        
        return number, over_confident
    except Exception as ex:
        #print(ex)
        return 0,False

# 計算二個框之間的重疊率
def calculate_iou(box1, box2):
    # 計算交集的座標
    xi1 = max(box1[0], box2[0])
    yi1 = max(box1[1], box2[1])
    xi2 = min(box1[2], box2[2])
    yi2 = min(box1[3], box2[3])

    # 計算交集的面積
    inter_area = max(xi2 - xi1, 0) * max(yi2 - yi1, 0)

    # 計算每個邊界框的面積
    box1_area = (box1[2] - box1[0]) * (box1[3] - box1[1])
    box2_area = (box2[2] - box2[0]) * (box2[3] - box2[1])

    # 計算聯集的面積
    union_area = box1_area + box2_area - inter_area

    # 計算交集比 (IOU)
    iou = inter_area / union_area if union_area != 0 else 0

    return iou

# 計算二二數字是否重疊
def check_overlapping(candidate_list):
    n = len(candidate_list)
    for i in range(n):
        for j in range(i + 1, n):
            box1 = [candidate_list[i]['dig_xmin'], candidate_list[i]['dig_ymin'],
                    candidate_list[i]['dig_xmax'], candidate_list[i]['dig_ymax']]
            box2 = [candidate_list[j]['dig_xmin'], candidate_list[j]['dig_ymin'],
                    candidate_list[j]['dig_xmax'], candidate_list[j]['dig_ymax']]

            if calculate_iou(box1, box2) > 0.85:
                return True
    return False   

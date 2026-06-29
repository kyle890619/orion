from pathlib import Path

import torch

from models.yolo import Model
from utils.torch_utils import select_device

# Verify inference
import numpy as np
from PIL import Image

import os
import logging

def custom(path_or_model='path/to/model.pt', autoshape=True):
    """custom mode

    Arguments (3 options):
        path_or_model (str): 'path/to/model.pt'
        path_or_model (dict): torch.load('path/to/model.pt')
        path_or_model (nn.Module): torch.load('path/to/model.pt')['model']

    Returns:
        pytorch model
    """
    model = torch.load(path_or_model, map_location=torch.device('cpu')) if isinstance(path_or_model, str) else path_or_model  # load checkpoint
    if isinstance(model, dict):
        model = model['ema' if model.get('ema') else 'model']  # load model

    hub_model = Model(model.yaml).to(next(model.parameters()).device)  # create
    hub_model.load_state_dict(model.float().state_dict())  # load state_dict
    hub_model.names = model.names  # class names
    if autoshape:
        hub_model = hub_model.autoshape()  # for file/URI/PIL/cv2/np inputs and NMS
    device = select_device('0' if torch.cuda.is_available() else 'cpu')  # default to GPU if available
    return hub_model.to(device)

model = custom(path_or_model='./weights/best_yolov7_lable2_20230911.pt')  # custom example
# model = create(name='yolov7', pretrained=True, channels=3, classes=80, autoshape=True)  # pretrained example
print('YOLO v7 model loaded')
logging.info('YOLO v7 model loaded')

def yolov7_detect(imgs):
    # 設定IoU門檻值
    model.iou = 0.5
    # 設定信心值
    model.conf = 0.5

    results = model(imgs)  # batched inference
    #results.save()
    df_prediction = results.pandas().xyxy[0]
    dict_prediction = df_prediction.to_dict()

    logging.info('yolov7 detections')
    logging.info(dict_prediction)
    
    return dict_prediction
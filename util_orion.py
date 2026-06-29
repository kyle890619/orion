import json

def load_exch_imageidentify_cfg():
    with open("/opt/orion/config.json") as jsonFile:
        data = json.load(jsonFile)
        exch_imageidentify = data['exch.imageidentify']
        #print(fs_path)

        account = exch_imageidentify['account']
        pwd = exch_imageidentify['pwd']
        dbip = exch_imageidentify['dbip']
        dbport = exch_imageidentify['dbport']
        service_name = exch_imageidentify['service_name']

    return  account, pwd, dbip, dbport, service_name


def load_dcms_SL_DISTRCONFIRM_cfg():
    with open("/opt/orion/config.json") as jsonFile:
        data = json.load(jsonFile)
        exch_imageidentify = data['dcms.SL_DISTRCONFIRM']
        #print(fs_path)

        account = exch_imageidentify['account']
        pwd = exch_imageidentify['pwd']
        dbip = exch_imageidentify['dbip']
        dbport = exch_imageidentify['dbport']
        service_name = exch_imageidentify['service_name']

    return  account, pwd, dbip, dbport, service_name
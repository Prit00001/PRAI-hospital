from pathlib import Path
import hashlib, io, tarfile, urllib.request
MODELS={'PP-OCRv5_mobile_det':'50446e5d01ac2a73d5319c89513281f6578414c888c602f9af13f93feefffc58',
'en_PP-OCRv5_mobile_rec':'e595b4cf2ffad19fbb5a61ba345d63939577a3ab8717b6e5995642590c9101b4'}
if __name__=='__main__':
    for model,digest in MODELS.items():
        print('Preparing',model)
        local=Path(model+'.tar')
        url='https://paddle-model-ecology.bj.bcebos.com/paddlex/official_inference_model/paddle3.0.0/'+model+'_infer.tar'
        raw=local.read_bytes() if local.exists() else urllib.request.urlopen(url,timeout=120).read()
        if hashlib.sha256(raw).hexdigest()!=digest:raise ValueError('Model archive differs from tested release')
        with tarfile.open(fileobj=io.BytesIO(raw)) as tf:
            tf.extractall('models',filter='data')

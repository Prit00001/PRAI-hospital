import os,subprocess,io
from pathlib import Path
from functools import lru_cache
from PIL import Image
from setup_models import MODELS
@lru_cache(maxsize=1)
def model():
    os.environ['PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK']='True'
    from paddleocr import PaddleOCR
    det,rec=MODELS
    return PaddleOCR(text_detection_model_name=det,text_recognition_model_name=rec,
        text_detection_model_dir=str(Path('models',det+'_infer').resolve()),
        text_recognition_model_dir=str(Path('models',rec+'_infer').resolve()),
        use_doc_orientation_classify=False,use_doc_unwarping=False,use_textline_orientation=False,
        device='cpu',enable_mkldnn=False,cpu_threads=2)
def scan(png):
    pref=os.getenv('PRAI_OCR','auto')
    fallback=''
    if pref=='paddle' or (pref=='auto' and all(Path('models',k+'_infer','inference.json').exists() for k in MODELS)):
        try:
            import numpy as np
            result=model().predict(np.asarray(Image.open(io.BytesIO(png)).convert('RGB'))[:,:,::-1].copy())[0]
            lines=[dict(text=t,score=round(float(score),3),box=list(map(int,box))) for t,score,box in zip(result['rec_texts'],result['rec_scores'],result['rec_boxes'])]
            if lines:return '\n'.join(l['text'] for l in lines),'PaddleOCR v5',lines
            if pref=='paddle':return '','PaddleOCR v5',[]
            fallback=' (empty PaddleOCR result)'
        except Exception as e:
            if pref=='paddle':raise
            fallback=' (PaddleOCR unavailable)'
    text=subprocess.run(['tesseract','stdin','stdout','-l','eng','--psm','6'],input=png,capture_output=True,timeout=35,check=True).stdout.decode()
    return text,'Tesseract'+fallback,[]

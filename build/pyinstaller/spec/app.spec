# -*- mode: python ; coding: utf-8 -*-
from PyInstaller.utils.hooks import collect_data_files
from PyInstaller.utils.hooks import collect_submodules
from PyInstaller.utils.hooks import collect_all

datas = []
binaries = []
hiddenimports = ['flask', 'flask_cors', 'sqlalchemy', 'sqlalchemy.dialects.sqlite', 'joblib', 'pandas', 'numpy', 'scipy', 'scipy.sparse', 'scipy.special', 'sklearn', 'sklearn.utils._cython_blas', 'sklearn.neighbors._typedefs', 'sklearn.neighbors._quad_tree', 'sklearn.tree._utils', 'sklearn.ensemble', 'sklearn.ensemble._forest', 'sklearn.ensemble._gb', 'sklearn.linear_model', 'sklearn.pipeline', 'sklearn.preprocessing', 'sklearn.decomposition', 'sklearn.feature_extraction.text', 'xgboost', 'xgboost.core', 'xgboost.sklearn', 'textstat', 'spacy', 'torch', 'torch.nn', 'torch.nn.functional', 'torch.utils.data', 'transformers', 'transformers.models.distilbert', 'transformers.models.bert', 'transformers.tokenization_utils_base', 'transformers.tokenization_utils_fast', 'sentence_transformers', 'huggingface_hub', 'tokenizers', 'safetensors', 'accelerate', 'pickle', 'csv']
datas += collect_data_files('sklearn')
datas += collect_data_files('scipy')
datas += collect_data_files('torch')
datas += collect_data_files('safetensors')
hiddenimports += collect_submodules('sklearn')
hiddenimports += collect_submodules('scipy')
tmp_ret = collect_all('spacy')
datas += tmp_ret[0]; binaries += tmp_ret[1]; hiddenimports += tmp_ret[2]
tmp_ret = collect_all('thinc')
datas += tmp_ret[0]; binaries += tmp_ret[1]; hiddenimports += tmp_ret[2]
tmp_ret = collect_all('srsly')
datas += tmp_ret[0]; binaries += tmp_ret[1]; hiddenimports += tmp_ret[2]
tmp_ret = collect_all('catalogue')
datas += tmp_ret[0]; binaries += tmp_ret[1]; hiddenimports += tmp_ret[2]
tmp_ret = collect_all('preshed')
datas += tmp_ret[0]; binaries += tmp_ret[1]; hiddenimports += tmp_ret[2]
tmp_ret = collect_all('cymem')
datas += tmp_ret[0]; binaries += tmp_ret[1]; hiddenimports += tmp_ret[2]
tmp_ret = collect_all('blis')
datas += tmp_ret[0]; binaries += tmp_ret[1]; hiddenimports += tmp_ret[2]
tmp_ret = collect_all('en_core_web_sm')
datas += tmp_ret[0]; binaries += tmp_ret[1]; hiddenimports += tmp_ret[2]
tmp_ret = collect_all('xgboost')
datas += tmp_ret[0]; binaries += tmp_ret[1]; hiddenimports += tmp_ret[2]
tmp_ret = collect_all('textstat')
datas += tmp_ret[0]; binaries += tmp_ret[1]; hiddenimports += tmp_ret[2]
tmp_ret = collect_all('sentence_transformers')
datas += tmp_ret[0]; binaries += tmp_ret[1]; hiddenimports += tmp_ret[2]
tmp_ret = collect_all('tokenizers')
datas += tmp_ret[0]; binaries += tmp_ret[1]; hiddenimports += tmp_ret[2]


a = Analysis(
    ['D:\\Projects\\essay Grader\\server\\app.py'],
    pathex=['D:\\Projects\\essay Grader\\server'],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=['torch.cuda', 'torch.distributed', 'torch._inductor', 'torch._dynamo', 'torch._functorch', 'torch.testing', 'torch.utils.tensorboard', 'caffe2', 'transformers.models.llama', 'transformers.models.gpt2', 'transformers.models.gpt_neo', 'transformers.models.t5', 'transformers.models.whisper', 'transformers.models.clip', 'transformers.models.vit', 'transformers.models.wav2vec2', 'transformers.models.stable_diffusion', 'transformers.testing_utils', 'scipy.stats.tests', 'scipy.special.tests', 'scipy.linalg.tests', 'scipy.sparse.tests', 'scipy.optimize.tests', 'sklearn.tests', 'xgboost.testing', 'pytest', 'tkinter', '_tkinter', 'matplotlib', 'IPython', 'notebook', 'PIL', 'cv2', 'triton'],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='app',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=['D:\\Projects\\essay Grader\\build\\icon.ico'],
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='app',
)

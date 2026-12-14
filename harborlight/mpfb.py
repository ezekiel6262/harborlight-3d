"""Locate the MPFB (MakeHuman) add-on, whichever extension repository it was installed into."""
import importlib, sys, addon_utils


def _find():
    for mod in addon_utils.modules():
        name = mod.__name__
        if name.endswith('.mpfb') or name == 'mpfb':
            return name
    raise RuntimeError('MPFB add-on not found. Run setup first:  blender -b --online-mode -P setup/setup.py')


PKG = _find()
if not addon_utils.check(PKG)[1]:
    addon_utils.enable(PKG, default_set=True)
HumanService = importlib.import_module(PKG + '.services.humanservice').HumanService
TargetService = importlib.import_module(PKG + '.services.targetservice').TargetService
FaceService = importlib.import_module(PKG + '.services.faceservice').FaceService
LocationService = importlib.import_module(PKG + '.services.locationservice').LocationService


def data_dir():
    """MPFB user-data folder, where setup.py unpacks the CC0 MakeHuman assets."""
    return LocationService.get_user_data()

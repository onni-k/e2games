from re import search
from setuptools import setup
import setup_translate

pkg = 'Extensions.E2games'
with open('E2games/__init__.py', encoding='utf-8') as f:
    version = search(r'__version__ = "([^"]+)"', f.read()).group(1)  # The version is only kept there.

setup(name='enigma2-plugin-extensions-e2games',
       version=version,
       description="A collection of games for the remote control",
       package_dir={pkg: 'E2games'},
       packages=[pkg],
       package_data={pkg: ['*.png', '*.txt', '*.dat', 'images/*.svgz', 'images/wqhd/*/*.png', 'locale/*/LC_MESSAGES/*.mo']},
       cmdclass=setup_translate.cmdclass,  # for translation
      )

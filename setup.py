"""CodeCanvas - Lightweight Code Screenshot Beautification & Social Sharing Engine

轻量级代码截图美化与社交分享引擎
"""

from setuptools import setup, find_packages

setup(
    name='codecanvas',
    version='1.0.0',
    author='gitstq',
    author_email='',
    description='🎨 CodeCanvas - Lightweight Code Screenshot Beautification & Social Sharing Engine | 轻量级代码截图美化与社交分享引擎',
    long_description=open('README.md', encoding='utf-8').read() if True else '',
    long_description_content_type='text/markdown',
    url='',
    license='MIT',
    python_requires='>=3.8',
    packages=find_packages(where='src'),
    package_dir={'': 'src'},
    package_data={
        'codecanvas': [
            'themes/*.yaml',
            'themes/*.yml',
            'templates/*.yaml',
            'templates/*.yml',
            'web/static/**/*',
            'web/templates/**/*',
        ],
    },
    include_package_data=True,
    install_requires=[
        'Pillow>=9.0.0',
        'Pygments>=2.12.0',
    ],
    extras_require={
        'web': [],
        'dev': [
            'pytest>=7.0',
            'pytest-cov>=4.0',
        ],
    },
    entry_points={
        'console_scripts': [
            'codecanvas=codecanvas.cli:main',
        ],
    },
    classifiers=[
        'Development Status :: 4 - Beta',
        'Intended Audience :: Developers',
        'License :: OSI Approved :: MIT License',
        'Programming Language :: Python :: 3',
        'Programming Language :: Python :: 3.8',
        'Programming Language :: Python :: 3.9',
        'Programming Language :: Python :: 3.10',
        'Programming Language :: Python :: 3.11',
        'Programming Language :: Python :: 3.12',
        'Topic :: Multimedia :: Graphics',
        'Topic :: Software Development :: Libraries :: Python Modules',
    ],
)

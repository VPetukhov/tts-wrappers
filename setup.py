from setuptools import setup, find_packages

setup(
    name="tts-wrappers",
    version="0.1.0",
    packages=find_packages(),
    install_requires=[
        "google-cloud-texttospeech",
        "yandex-speechkit",
        "pydub",
        "requests",
    ],
    python_requires=">=3.7",
    author="Vitaly Petukhov",
    description="A collection of wrappers for various text-to-speech services",
    long_description=open("README.md").read(),
    long_description_content_type="text/markdown",
    classifiers=[
        "Programming Language :: Python :: 3",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
    ],
)

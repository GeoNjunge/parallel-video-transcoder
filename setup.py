from setuptools import setup, find_packages

setup(
    name="parallel_video_transcoder",
    version="1.0.0",
    description="A high-performance concurrent media transcoding engine.",
    author="George Njunge",
    packages=find_packages(),
    install_requires=[
        "python-dotenv>=1.0.0",
    ],
    entry_points={
        "console_scripts": [
            "transcode-cli=converter.parallel_convert:main",
        ],
    },
    python_requires=">=3.8",
)
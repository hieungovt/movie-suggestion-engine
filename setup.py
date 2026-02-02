from setuptools import setup,find_packages

with open("requirements.txt") as f:
    requirements = f.read().splitlines()

setup(
    name="Movie_Recommendation_Engine",
    version="0.1",
    author="Hieu Ngo",
    packages=find_packages(),
    install_requires = requirements,
)
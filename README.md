apt update 
apt upgrade
git clone https://github.com/sinaqafar/SUPERYAB.git
cd SUPERYAB
docker build -t restricted-content-dl .
docker run -it --rm -v rcdl-downloads:/app/downloads restricted-content-dl

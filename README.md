git clone https://github.com/sinaqafar/SUPERYAB.git
cd SUPERYAB
apt update 
apt upgrade
docker build -t restricted-content-dl .
docker run -it --rm -v rcdl-downloads:/app/downloads restricted-content-dl

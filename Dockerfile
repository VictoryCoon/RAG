FROM registry.access.redhat.com/ubi8/ubi:8.10

RUN dnf install -y python3.12 python3.12-pip && dnf clean all && rm -rf /var/cache/dnf

WORKDIR /app

COPY requirements.txt .

RUN python3.12 -m pip install --no-cache-dir --upgrade pip && python3.12 -m pip install --no-cache-dir -r requirements.txt

COPY . .

CMD ["python3.12", "main.py"]

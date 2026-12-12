#!/bin/bash
# ============================================================
#  Smart Library — AWS EC2 Deployment Script
#  Run this ON your EC2 instance after SSH-ing in.
# ============================================================
set -e

echo "=== Smart Library EC2 Setup ==="

# 1. Install Docker (Engine + Compose v2 plugin)
if ! command -v docker &> /dev/null; then
    echo "Installing Docker..."
    sudo apt-get update
    sudo apt-get install -y docker.io docker-compose-v2 || sudo apt-get install -y docker.io docker-compose
    sudo systemctl enable docker
    sudo systemctl start docker
    sudo usermod -aG docker "$USER"
    echo "Docker installed. You may need to log out and back in for group changes."
fi

# 2. Create project directory
mkdir -p /home/ubuntu/smart-library
cd /home/ubuntu/smart-library

# 3. Write a starter .env file (edit it with your real credentials afterwards).
#    NOTE: instance id is resolved first and injected, so the value is literal
#    rather than the un-expanded $(curl ...) command.
INSTANCE_ID="$(curl -s http://169.254.169.254/latest/meta-data/instance-id 2>/dev/null || echo unknown)"

cat > .env << EOF
# --- Database (AWS RDS PostgreSQL) ---
# DB_BACKEND=sqlite forces the SQLAlchemy engine (required for RDS; "auto" would pick
# Supabase if SUPABASE_URL happened to be configured).
DB_BACKEND=sqlite
DATABASE_URL=postgresql+psycopg2://LIBRARY_ADMIN:YOUR_PASSWORD@YOUR_RDS_ENDPOINT:5432/library

# --- Auth ---
SECRET_KEY=GENERATE_A_RANDOM_STRING_HERE
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=1440

# --- CORS (set to your front-end origin in production) ---
CORS_ORIGINS=*

# --- Fine rules ---
FINE_PER_DAY_RUPEES=5
LOAN_PERIOD_DAYS=14
MAX_BOOKS_PER_STUDENT=3

# --- AWS Cloud ---
AWS_REGION=ap-south-1
S3_BUCKET=smart-library-books
# Leave keys blank to use the IAM role attached to EC2
AWS_ACCESS_KEY_ID=
AWS_SECRET_ACCESS_KEY=
EC2_INSTANCE_ID=${INSTANCE_ID}
EOF

echo ""
echo "=== .env created. Edit it with your RDS credentials before starting. ==="
echo "    nano .env"
echo ""

# 4. Build and run with Docker Compose.
echo "=== To start the app: ==="
echo "    cd /home/ubuntu/smart-library"
echo "    # Copy your project files here first, then:"
echo "    sudo docker compose up -d --build backend"
echo ""
echo "=== Health check (after starting): ==="
echo "    curl http://localhost:8000/health"
echo ""
echo "=== Don't forget: ==="
echo "    1. Open port 8000 in your EC2 Security Group"
echo "    2. Ensure the RDS security group allows EC2 inbound on port 5432"
echo "    3. Create an S3 bucket named 'smart-library-books' (or change .env)"
echo "    4. Attach an IAM role with S3 access to your EC2 instance"

# Nexus CRM Connection Guide

This guide explains how to connect your **Salesforce SaaS/PaaS apps** and your **EC2 instance** to this Data Analysis Hub.

## 1. Connecting Salesforce (SaaS & PaaS)

To pull **Leads** and **Opportunities** from Salesforce, the application needs API access.

### Step 1: Get Your Credentials
You will need the following information from your Salesforce account:
- **Username**: Your Salesforce login email.
- **Password**: Your Salesforce login password.
- **Security Token**: 
  - Log in to Salesforce.
  - Click your avatar (top right) -> **Settings**.
  - In the left menu, search for **Reset My Security Token**.
  - Check your email for the new token.
- **Domain**: `login` for production/developer editions, or `test` for sandboxes.

### Step 2: Configure Environment
1. Copy the `.env.example` file to a new file named `.env`:
   ```bash
   cp .env.example .env
   ```
2. Open `.env` and fill in your Salesforce credentials.

### Step 3: Verify Connection
- Run the app (locally or on EC2).
- Navigate to **Data Sync & Config**.
- Click **🔄 Sync Salesforce Data Now**.

---

## 2. Deploying to EC2 Instance (Using your .pem file)

To host this dashboard on your EC2 instance, follow these exact steps.

### Step 1: Connect via SSH
You need your `.pem` key file and the **Public IP** of your instance.

1.  **Open your terminal** (PowerShell, CMD, or Bash) on your computer.
2.  **Navigate to the folder** where your `.pem` file is stored:
    ```powershell
    cd C:\path\to\your\key\folder
    ```
3.  **Set correct permissions** (crucial for SSH):
    *   *Windows*: Right-click file -> Properties -> Security -> Advanced. Ensure ONLY your user has read access.
    *   *Linux/Mac*: `chmod 400 your-key.pem`
4.  **Run the SSH command**:
    Replace `<your-key.pem>` with your filename and `<your-ip>` with the Public IP from the AWS console.
    ```bash
    # For Amazon Linux / RedHat instances:
    ssh -i "your-key.pem" ec2-user@<your-ip>

    # For Ubuntu instances:
    ssh -i "your-key.pem" ubuntu@<your-ip>
    ```

### Step 2: Install Docker on the EC2
Once logged in, run these commands to set up the environment:
```bash
sudo yum update -y
sudo yum install docker -y
sudo systemctl start docker
sudo systemctl enable docker
sudo usermod -a -G docker ec2-user # Allow running docker without sudo (re-login required)
```

### Step 3: Launch the Project
1. **Clone your project**:
   ```bash
   git clone https://github.com/bramhabajannavar/data-analysis-app.git
   cd data-analysis-app
   ```
2. **Create your .env file**:
   ```bash
   nano .env
   ```
   Paste your SaaS and PaaS credentials (copy from `.env.example`).
3. **Start the containers**:
   ```bash
   docker-compose up -d --build
   ```

### Step 4: Open Port 8501 in AWS
1. In AWS Console -> EC2 -> Security Groups.
2. Select the group for your instance -> **Edit Inbound Rules**.
3. Add **Custom TCP**, Port **8501**, Source **0.0.0.0/0**.
4. Access at: `http://<your-instance-ip>:8501`

---

## 3. Integrating Salesforce PaaS Apps
If you have custom apps running on Salesforce PaaS (Lightning/Apex):
- This hub uses the **Salesforce REST API**.
- Any custom objects or data created by your PaaS apps can be queried by modifying the SOQL queries in `app.py` (see `sync_salesforce_data` function).
- Example: `SELECT MyCustomField__c FROM MyCustomObject__c`

---

## 4. Troubleshooting
- **Connection Error**: Ensure "API Enabled" is checked in your Salesforce User Profile.
- **EC2 Access**: Check if Port 8501 is really open and that the Docker container is running (`docker ps`).
- **MongoDB**: The `docker-compose` setup includes a MongoDB container. If you want to use an external DB, update the `MONGO_URI` in `.env`.

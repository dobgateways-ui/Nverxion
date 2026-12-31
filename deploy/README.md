# Debian 13 deployment
On an Ansible controller install ansible-core and configure SSH key access with sudo. Clone this repository, copy deploy/inventory.ini.example to deploy/inventory.ini and edit host/user.
Run: ansible-playbook -i deploy/inventory.ini deploy/site.yml --ask-become-pass
Access privately: ssh -N -L 8080:127.0.0.1:8080 USER@SERVER then open http://localhost:8080.
Backup after paper database initialization: ansible-playbook -i deploy/inventory.ini deploy/backup.yml --ask-become-pass
Update by rerunning site.yml. Pin a tested commit with -e app_ref=COMMIT_SHA. Back up before updating. Private repository requires preconfigured Git credentials on target. Existing nginx sites are not removed. No public TLS endpoint is configured intentionally: current app is single-user and has no authentication. No live brokerage or banking services are enabled. Health check verifies HTTP readiness, not all trading features. Deployment has not been tested on a real Debian host.

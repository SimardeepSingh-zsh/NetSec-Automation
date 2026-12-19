import getpass
import logging
import os
from datetime import datetime

from netmiko import ConnectHandler, NetMikoTimeoutException, NetMikoAuthenticationException

# Set up logging
logging.basicConfig(filename='netmiko.log', level=logging.INFO)
logger = logging.getLogger("netmiko")

def configure_device(device, config_commands):
    try:
        logger.info(f"Connecting to device {device['ip']}")
        connection = ConnectHandler(**device)

        logger.info(f"Retrieving current configuration from device {device['ip']}")
        output = connection.send_command('show run')
        # The running config contains secrets (enable/user hashes, SNMP
        # communities, keys), so keep it out of the shared log file and save
        # it as an owner-only backup instead.
        backup_path = save_backup(device['ip'], output)
        logger.info(f"Saved running configuration backup to {backup_path}")

        logger.info(f"Applying configuration to device {device['ip']}")
        output = connection.send_config_set(config_commands)
        logger.info(output)

        connection.disconnect()
        logger.info(f"Disconnected from device {device['ip']}")

    except (NetMikoTimeoutException, NetMikoAuthenticationException) as e:
        logger.error(f"Failed to connect to device {device['ip']}: {str(e)}")

def save_backup(ip, config_text):
    os.makedirs('backups', mode=0o700, exist_ok=True)
    path = os.path.join('backups', f"{ip}-{datetime.now():%Y%m%d-%H%M%S}.cfg")
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, 'w') as backup:
        backup.write(config_text)
    return path


if __name__ == '__main__':
    # Credentials come from the environment or a prompt, never from the code.
    device = {
        'device_type': 'cisco_ios',
        'ip': os.environ.get('DEVICE_IP', '10.0.0.1'),
        'username': os.environ.get('DEVICE_USERNAME') or input('Username: '),
        'password': os.environ.get('DEVICE_PASSWORD') or getpass.getpass('Password: '),
    }

    # Define a new VLAN
    vlan_config = ['vlan 10', 'name New_VLAN']

    # Configure the device
    configure_device(device, vlan_config)
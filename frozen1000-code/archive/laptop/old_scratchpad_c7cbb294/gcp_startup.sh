#!/bin/bash
# first boot: NVIDIA server driver with Vulkan (needed for Isaac RTX rendering), python, ffmpeg
if [ ! -f /var/lib/rss_setup_done ]; then
  export DEBIAN_FRONTEND=noninteractive
  apt-get update -y
  apt-get install -y nvidia-driver-580-server libvulkan1 vulkan-tools python3.11 python3.11-venv python3-pip ffmpeg git rsync
  touch /var/lib/rss_setup_done
  reboot
fi

---
author: Demo User
title: Backup of the home server
description: When the backup runs, where it goes and how long it is kept.
tags: [homelab]
---
# Backup of the home server

- Tool: restic
- The nightly backup starts at 02:00.
- The backup disk is mounted at `/mnt/backup`.
- Kept: 7 daily, 4 weekly and 12 monthly snapshots.
- Offsite copy: every Sunday.

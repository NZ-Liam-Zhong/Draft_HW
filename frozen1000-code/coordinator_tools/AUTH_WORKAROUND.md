# Laptop gcloud auth expired (until the user runs `gcloud auth login`)
Workaround (no identity change; uses the existing VM SSH key and the VMs' own service account):
- VM shell:   ssh -o BatchMode=yes -o ConnectTimeout=20 <vm>.<zone>.domino-514406 '<cmd>'
              e.g. rss-fix-l4h.asia-southeast1-c.domino-514406, rss-fix-l4.asia-southeast1-a.domino-514406
- Bucket ops: run them ON a VM over ssh, e.g. ssh rss-fix-l4d.asia-southeast1-c.domino-514406 'gcloud storage cat gs://...'
- Laptop -> bucket upload: scp the file to a VM, then gcloud storage cp from there.
- scp:        scp -o BatchMode=yes file <vm>.<zone>.domino-514406:/path
- shared_deploy.py uses gcloud compute ssh/scp and the bucket, so run it ON a VM (copy it there), or wait for auth.
Do NOT switch gcloud accounts or change gcloud config.

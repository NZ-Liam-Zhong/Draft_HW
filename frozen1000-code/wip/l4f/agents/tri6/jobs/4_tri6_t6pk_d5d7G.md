# Job t6pk_d5d7G (owner tri6, rss-fix-l4f)
Purpose: isaac_pack release test: t6pk_d5d7a inputs on the film coil GRAFT bundle fe075c9a (scratch/film/coil_d5d7/graft), for the film coil-stiffness gate
Est.: 1 Isaac slot, 10-60 min.
Runner: bash
Result: self
Timeout: 150
## Setup
mkdir -p ~/rss/pool/tri6_t6pk_d5d7G && cd ~/rss/pool/tri6_t6pk_d5d7G && rm -rf t6pk_d5d7G && gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/tri6/t6pk_d5d7G/t6pk_d5d7G.tgz . && echo "5ead565aca530af2831589544ac2cb4a  t6pk_d5d7G.tgz" | md5sum -c && tar xzf t6pk_d5d7G.tgz && rm t6pk_d5d7G.tgz
## Run
cd ~/rss/pool/tri6_t6pk_d5d7G/t6pk_d5d7G && bash packjob.sh t6pk_d5d7G 0
## Output
self (out.tgz + RESULT.md uploaded by packjob.sh to gs://rss-frozen1000-sync/jobpool/out/tri6/t6pk_d5d7G/)

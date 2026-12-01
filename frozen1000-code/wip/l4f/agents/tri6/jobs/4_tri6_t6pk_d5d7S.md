# Job t6pk_d5d7S (owner tri6, rss-fix-l4f)
Purpose: isaac_pack release test (control): t6pk_d5d7a inputs on the SHIPPED bundle 9f710fff, for the film coil-stiffness gate (release speed + device throw)
Est.: 1 Isaac slot, 10-60 min.
Runner: bash
Result: self
Timeout: 150
## Setup
mkdir -p ~/rss/pool/tri6_t6pk_d5d7S && cd ~/rss/pool/tri6_t6pk_d5d7S && rm -rf t6pk_d5d7S && gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/tri6/t6pk_d5d7S/t6pk_d5d7S.tgz . && echo "a1d6fac1aee9171510ee3709c42d0fa1  t6pk_d5d7S.tgz" | md5sum -c && tar xzf t6pk_d5d7S.tgz && rm t6pk_d5d7S.tgz
## Run
cd ~/rss/pool/tri6_t6pk_d5d7S/t6pk_d5d7S && bash packjob.sh t6pk_d5d7S 0
## Output
self (out.tgz + RESULT.md uploaded by packjob.sh to gs://rss-frozen1000-sync/jobpool/out/tri6/t6pk_d5d7S/)

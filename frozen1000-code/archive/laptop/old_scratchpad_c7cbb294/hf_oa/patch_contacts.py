import sys
p = sys.argv[1]; s = open(p).read()
old_c = "        requirements=SimRequirements(domain='rod',contacts=contacts_with('surface','fixtures','hands',pre+'_keyholder',pre+'_bag',coupling='one_way'),self_contact=False)"
new_c = ("        # Stock cords touch every object and soft piece, both ways (was: own holder/bag only, one-way), so the packs\n"
         "        # rest on each other as they do in Isaac instead of sinking through their neighbours.\n"
         "        requirements=SimRequirements(domain='rod',contacts=contacts_with('surface','fixtures','hands','objects','deformables'),self_contact=False)")
old_b = "sim=SimRequirements(domain='bag',contacts=contacts_with('surface','fixtures','hands',pre+'_keyholder',pre+'_cord',coupling='one_way'),self_contact=True)"
new_b = "sim=SimRequirements(domain='bag',contacts=contacts_with('surface','fixtures','hands','objects','deformables'),self_contact=True)"
assert s.count(old_c) == 1 and s.count(old_b) == 1
s = s.replace(old_c, new_c).replace(old_b, new_b)
s = s.replace("    # Place complete envelopes in disjoint vertical layers.", "    # Stock films touch every object and soft piece both ways (hand fix 2026-11-06; was own holder/cord only).\n    # Place complete envelopes in disjoint vertical layers.", 1)
open(p, "w").write(s)

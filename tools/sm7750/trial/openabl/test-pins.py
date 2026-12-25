from lab import check_pair

a,b=b'rootA',b'rootB'
pair=[a,b]
programs=[b'first'+a+b,b'second'+b+a]
check_pair(programs,pair)
for bad in ([programs[0]]*2, [programs[0],b], [a,programs[1]],
            [programs[0],programs[1]+a], [programs[0],programs[1][:-1]]):
    try:
        check_pair(bad,pair)
    except ValueError:
        continue
    raise AssertionError('accepted incomplete boot pair')
print('PASS mismatched, stale and duplicate boot pins rejected')

"""Minimum vertex cover solver: exact sizes for batches of graphs.

Reads the batch from $MAKEFUN_INPUT_DIR/<id>.in (fallback /input) and
writes one answer per line to $MAKEFUN_OUTPUT_DIR/<id>.out (fallback
/output).  Each graph's cover size is its vertex count minus the size
of a maximum independent set, found per connected component by a
bitmask branch-and-reduce search: vertices of degree at most one are
taken into the independent set outright (a leaf, or an isolated
vertex), as is a degree-two vertex whose neighbours are adjacent,
and a degree-two vertex with non-adjacent neighbours is folded into
them; otherwise the search branches on a vertex of most neighbours,
taking it or dropping it.  A greedy independent set gives the first lower
bound, and a greedy partition of the vertices left into cliques
bounds how many more an independent set can take, since it takes at
most one vertex from each clique.
"""

import os

_BITS = [1 << v for v in range(40)]


def _alpha(adj, mask):
    """Size of a maximum independent set within the vertex set mask."""
    # Greedy independent set, fewest neighbours first: a lower bound.
    best = 0
    greedy = mask
    while greedy:
        chosen = 0
        chosen_deg = 99
        rest = greedy
        while rest:
            bit = rest & -rest
            vertex = bit.bit_length() - 1
            deg = (adj[vertex] & greedy).bit_count()
            if deg < chosen_deg:
                chosen_deg = deg
                chosen = bit | adj[vertex]
                if deg <= 1:
                    break
            rest ^= bit
        best += 1
        greedy &= ~chosen

    def expand(adj, mask, cur):
        nonlocal best
        while mask:
            count = mask.bit_count()
            if cur + count <= best:
                return
            branch = 0
            branch_deg = -1
            take = 0
            fold = 0
            rest = mask
            while rest:
                bit = rest & -rest
                vertex = bit.bit_length() - 1
                neighbours = adj[vertex] & mask
                deg = neighbours.bit_count()
                if deg <= 1:
                    take = bit | neighbours
                    break
                if deg == 2:
                    low = neighbours & -neighbours
                    if adj[low.bit_length() - 1] & (neighbours ^ low):
                        take = bit | neighbours
                    else:
                        fold = neighbours
                    break
                if deg > branch_deg:
                    branch_deg = deg
                    branch = bit
                rest ^= bit
            if take:
                cur += 1
                mask &= ~take
                continue
            if fold:
                # Folding: a degree-two vertex whose neighbours are
                # not adjacent is replaced, with its neighbours, by
                # one vertex joined to all of theirs; the optimum
                # grows by exactly one over the folded graph, the
                # folded vertex standing for both neighbours.
                low = fold & -fold
                merged = (adj[low.bit_length() - 1]
                          | adj[(fold ^ low).bit_length() - 1])
                merged &= mask & ~fold & ~(1 << vertex)
                adj = adj.copy()
                adj[vertex] = merged
                rest = merged
                while rest:
                    bit = rest & -rest
                    adj[bit.bit_length() - 1] |= 1 << vertex
                    rest ^= bit
                cur += 1
                mask &= ~fold
                continue
            # Clique cover bound, abandoned as soon as it can no
            # longer prune this branch.
            limit = best - cur
            remaining = mask
            classes = 0
            while remaining:
                classes += 1
                if classes > limit:
                    break
                bit = branch if classes == 1 else remaining & -remaining
                remaining ^= bit
                cand = adj[bit.bit_length() - 1] & remaining
                while cand:
                    vertex = cand.bit_length() - 1
                    remaining ^= _BITS[vertex]
                    cand &= adj[vertex]
            if classes <= limit:
                return
            expand(adj, mask & ~(branch | adj[branch.bit_length() - 1]),
                   cur + 1)
            mask ^= branch
        if cur > best:
            best = cur

    expand(adj, mask, 0)
    return best


def _cover_size(n, adj):
    """Minimum vertex cover size of one graph given by adjacency masks."""
    remaining = (1 << n) - 1
    cover = 0
    while remaining:
        seed = remaining & -remaining
        component = seed
        frontier = seed
        while frontier:
            reached = 0
            rest = frontier
            while rest:
                bit = rest & -rest
                reached |= adj[bit.bit_length() - 1]
                rest ^= bit
            frontier = reached & remaining & ~component
            component |= frontier
        remaining &= ~component
        cover += component.bit_count() - _alpha(adj, component)
    return cover


def solve(data):
    """Answer every graph in one input batch; returns a list of ints."""
    numbers = list(map(int, data.split()))
    total = numbers[0]
    pos = 1
    answers = []
    for _ in range(total):
        n = numbers[pos]
        m = numbers[pos + 1]
        pos += 2
        adj = [0] * n
        edges = numbers[pos:pos + 2 * m]
        pos += 2 * m
        for u, v in zip(edges[0::2], edges[1::2]):
            adj[u] |= _BITS[v]
            adj[v] |= _BITS[u]
        answers.append(_cover_size(n, adj))
    return answers


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    name = ""
    for entry in os.listdir(in_dir):
        if entry.endswith(".in"):
            name = entry
            break
    with open(os.path.join(in_dir, name), "rb") as fh:
        data = fh.read()
    answers = solve(data)
    text = "\n".join(map(str, answers)) + "\n"
    out_name = name[:-3] + ".out" if name else "answer.out"
    with open(os.path.join(out_dir, out_name), "w") as fh:
        fh.write(text)


if __name__ == "__main__":
    main()

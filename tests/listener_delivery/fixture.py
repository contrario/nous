from .integration import pair

text = pair.replace("    instinct {\n        let item", """    mitosis {
        trigger: queue_depth > 5
        max_clones: 2
        cooldown: 120s
        verify: true
    }
    instinct {
        let item""")

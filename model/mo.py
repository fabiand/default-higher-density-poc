

class Series():
    series: None
    def __init__(self, cpu, memory):
        self.series = {
            "cpu": cpu,
            "memory":  memory
            }
    def get_dominant_series(self):
       pass 


data = {
    "nodeX": Series([2, 3, 4, 6, 7], [7, 6, 4, 4, 3]),
    "nodeI": Series([5, 5, 5, 5, 5], [5, 5, 5, 5, 5]),
    "nodeU": Series([3, 3, 3, 3, 3], [6, 6, 6, 6, 6])
}



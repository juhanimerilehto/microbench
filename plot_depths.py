# plot_depths.py
# Made for microbench plot generation from the results .csv file
import pandas as pd
import matplotlib.pyplot as plt

df = pd.read_csv("results/benchmark.csv")
df.boxplot(column="depth", by="compiler", grid=False)
plt.title("Post-routing Depth Distribution")
plt.suptitle("")
plt.ylabel("Circuit Depth")
plt.tight_layout()
plt.savefig("results/depth_boxplot.png", dpi=300)

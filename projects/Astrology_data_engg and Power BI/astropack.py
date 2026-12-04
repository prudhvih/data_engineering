import matplotlib.pyplot as plt
import csv

# 1. Define the X and Y data coordinates

def create_graph(age_plot,verdict_plot,verdict_by_ma):

# 2. Create the plot with optional styling (marker, color, line style)
#plt.plot(x, y, marker='o', color='blue', linestyle='-')
    x = age_plot
    y1 = verdict_plot
    y2 = verdict_by_ma


    fig, ax1 = plt.subplots()


    color = 'tab:red'
    ax1.set_xlabel('Age')
    ax1.set_ylabel('Cummulative Phase (Red) Net Phase (Blue)')
   
    ax1.plot(x, y1, color=color)
    ax1.tick_params(axis='y', labelcolor=color)

    # 3. Create the second plot sharing the same X-axis
    ax2 = ax1.twiny()  

    color = 'tab:blue'
    ax2.set_ylabel('Net phase (Blue)', color=color )
    # ax2.hist(x,bins = len(age_plot), range=(-3, 3))   #, color=color,alpha =0.5
    ax2.plot(x, y2, color=color) # for line type chart
    # ax2.bar(x, y2)
    ax2.tick_params(axis='y', labelcolor=color,)
   


    ax1.set_xticks(x[::9])
    ax1.spines['bottom'].set_position('zero')
    ax1.spines['bottom'].set_color((1.0, 0.75, 0.8, 0.7))       # Change color in RGBA code
    ax1.spines['bottom'].set_linewidth(2)     # Make it thicker
    ax1.spines['bottom'].set_linestyle('-')    # Make it dashed

# 4. Enable a grid (optional but helpful)
    plt.grid(True)
    # 4. Refine layout and show
    #fig.tight_layout()  
      
    return   plt.savefig('my_chart.png')
        # plt.show()


def createcsvfile(csv_file, file_name):

    # file_name=f"{csv_file}"
    path = f"C:/Users/HP/Desktop/AstroFiles/{file_name}.csv"

    file_path = path

    with open(file_path, "w", newline='', encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerows(csv_file)
  
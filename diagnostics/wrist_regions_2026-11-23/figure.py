"""Plot the actual wrist inputs and the effect of each single-region correction."""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.gridspec import GridSpec
from matplotlib.lines import Line2D

from analyze import HERE, WRIST, pixels_for, read_sources, views


def main():
    results = views.read(HERE / 'results.json')
    predicted, recorded = read_sources()
    fig = plt.figure(figsize=(11.5, 5.6), facecolor='white', layout='constrained')
    grid = GridSpec(2, 4, figure=fig, width_ratios=[1, 1, 1, 1.4], hspace=0.08, wspace=0.06)
    for row, plan in enumerate((195, 197)):
        for col, (mask, title) in enumerate(((0, 'Predicted'), (2, 'Middle corrected'), (7, 'Recorded'))):
            ax = fig.add_subplot(grid[row, col])
            ax.imshow(pixels_for(predicted, recorded, 'correct', mask, plan), interpolation='nearest')
            ax.set_xticks([])
            ax.set_yticks([])
            for spine in ax.spines.values():
                spine.set_visible(False)
            if row == 0:
                ax.set_title(title, fontsize=13, loc='left')
            if col == 0:
                ax.set_ylabel('195 · pickup' if plan == 195 else '197 · miss', fontsize=13, labelpad=7)
            if mask == 2:
                for boundary in (74.5, 148.5):
                    ax.axhline(boundary, color='white', linewidth=1.0, linestyle=(0, (4, 4)))
    ax = fig.add_subplot(grid[:, 3])
    labels = ['None', 'Upper', 'Middle', 'Lower', 'Upper + lower', 'All']
    masks = [0, 1, 2, 4, 5, 7]
    for idx, (label, mask) in enumerate(zip(labels, masks)):
        row = results['correct'][str(mask)]
        color = '#11645b' if row['winner'] == 195 else '#a84221'
        gap = 1000 * row['gap']
        ax.barh(idx, gap, height=.45, color=color)
        ax.annotate(f'{gap:+.2f}', (gap, idx), xytext=(4 if gap > 0 else -4, 0),
                    textcoords='offset points', va='center', ha='left' if gap > 0 else 'right', fontsize=10)
    ax.axvline(0, color='#555555', linewidth=.8)
    ax.set_yticks(range(len(labels)), labels, fontsize=10)
    ax.tick_params(axis='both', length=0)
    ax.set_xticks([])
    ax.set_ylim(len(labels)-.4, -.6)
    ax.set_xlim(-3.05, 4.2)
    ax.set_title('Which plan scores higher?', loc='left', fontsize=13)
    ax.set_xlabel('Mean score of 197 minus 195\n(× 1,000)', fontsize=10)
    for spine in ax.spines.values():
        spine.set_visible(False)
    handles = [Line2D([0], [0], lw=5, color=color, label=label) for color, label in
               (('#11645b', 'Pickup 195'), ('#a84221', 'Miss 197'))]
    ax.legend(handles=handles, loc='lower center', bbox_to_anchor=(.5, -.19), ncol=2, frameon=False, fontsize=9)
    fig.suptitle('Case 210  |  Correcting the middle of the wrist image changes the choice',
                 x=.035, ha='left', fontsize=16, weight='semibold')
    fig.savefig(HERE / 'wrist-regions.png', dpi=150, bbox_inches='tight')
    plt.close(fig)


if __name__ == '__main__':
    main()

"""Show what the two release plans did, with the distance measured from the traces."""
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

HERE = Path(__file__).resolve().parent
BASE = HERE.parents[1] / 'outputs/mug_release_native_reach_2026-11-16/mirror/artifacts'


def main():
    cases = json.loads((HERE / 'results.json').read_text())['native_reach']['cases']
    fig, axes = plt.subplots(2, 2, figsize=(7.8, 5.45), layout='constrained')
    for row, origin in enumerate(('226', '228')):
        for col, (plan, label) in enumerate((('lower15', 'Lower first'), ('inward30', 'Move inward first'))):
            data = cases[origin]['plans'][plan]
            with np.load(BASE / data['job'] / 'observations/416/observation.npz') as image:
                # Identical left-camera crop for all four panels. Preserve the native image aspect.
                crop = np.flipud(image['robot0_agentview_left_image'])[78:174, 86:190]
            ax = axes[row, col]
            ax.imshow(crop, interpolation='nearest')
            ax.set_xticks([])
            ax.set_yticks([])
            for spine in ax.spines.values():
                spine.set_visible(False)
            if row == 0:
                ax.set_title(label, fontsize=13)
            if col == 0:
                ax.set_ylabel(f'Start {origin}', fontsize=13)
            distance = 1000 * data['flags']['416']['xy_m']
            outcome = 'Finished' if data['success'] else 'Failed'
            ax.set_xlabel(f'{distance:.1f} mm from target  ·  {outcome}', fontsize=11,
                          color='#0e6259' if data['success'] else '#923719')
    fig.suptitle('Two saved starts, opposite successful moves', fontsize=15, weight='semibold')
    fig.savefig(HERE / 'release-comparison.png', dpi=165)
    plt.close(fig)


if __name__ == '__main__':
    main()

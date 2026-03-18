
    import pandas as pd
    import matplotlib.pyplot as plt
    import matplotlib.dates as mdates
    import numpy as np
    import matplotlib.patches as mpatches

    # Replace 'path/to/your/file.csv' with the actual path copied in the previous step
    file_path = '/content/drive/MyDrive/LTE_OPT_UECELL_HR_V.csv'
    df = pd.read_csv(file_path)

    # Display the first few rows of the DataFrame to verify
    df_filtered = df.iloc[:, [2, 11]].copy()
    df_filtered.columns = ['EUTRANCELLFDD', 'DL_PRB_UTI']
    df_filtered['DL_PRB_UTI'] = pd.to_numeric(df_filtered['DL_PRB_UTI'], errors='coerce')

    total_rows = len(df_filtered)
    null_count = df_filtered['DL_PRB_UTI'].isna().sum()
    null_pct = null_count / total_rows * 100
    valid_count = total_rows - null_count
    non_numeric_count = pd.to_numeric(df.iloc[:, 11], errors='coerce').isna().sum()

    df_filtered.dropna(subset=['DL_PRB_UTI'], inplace=True)

    print(f"Rows after dropping NaN : {len(df_filtered):,}")

    output_path = '/content/drive/MyDrive/LTE_OPT_UECELL_HR_V_clean.csv'
    df_filtered.to_csv(output_path, index=False)

    print(f" clean file saved to: {output_path}")



    print("=" * 50)
    print("DATA HEALTH REPORT")
    print("=" * 50)
    print(f" Total rows : {total_rows:,}")
    print(f" Valid rows : {valid_count:,}")
    print(f" NaN count : {null_count:,}")
    print(f" NaN percentage : {null_pct:.2f}%")
    print("-" * 50)

    if null_pct < 5:
      print("HEALTHY - NaN rate , 5%, safe to proceed with analysis.")

    elif null_pct < 20:
      print(" WARNING - NaN rate between 5-20%. ")

    else:
      print(" CRITICAL - Nan rate > 20%, do NOT proceed")

    cell_trend = (
        df_filtered
        .groupby('EUTRANCELLFDD')['DL_PRB_UTI']
        .agg(['mean', 'median', 'std', 'count'])
        .reset_index()
        .sort_values('mean', ascending=False)

    )

    CRITICAL_THRESHOLD = 80
    WARNING_THRESHOLD = 60
    LOW_THRESHOLD = 20

    def classify_cell(mean_prb):
      if mean_prb >= CRITICAL_THRESHOLD:
        return 'CONGESTED'
      elif mean_prb >= WARNING_THRESHOLD:
        return 'HIGH LOAD'
      elif mean_prb >= LOW_THRESHOLD:
        return 'NORMAL'
      else:
        return 'UNDERUTILIZED'

    cell_trend['status'] = cell_trend['mean'].apply(classify_cell)

    status_counts = cell_trend['status'].value_counts()

    print("=" * 60)
    print("NETWORK OPTIMIZATION REPORT - DL PRB UTILIZATION")
    print("=" * 60)
    print(f"\n{'Status':20} {'Cells':>8} {'% of Network':>15}")
    print("-" * 45)
    for status, count in status_counts.items():
      pct = count / len(cell_trend) * 100
      print(f"{status:<20} {count:>8,} {pct:>14.1f}%")

    print("\n")


##########SCATTER PLOT#################
cell_ranked = cell_trend[['EUTRANCELLFDD', 'mean']].copy()
cell_ranked.rename(columns={'mean': 'prb_mean'}, inplace=True)
cell_ranked = cell_ranked.sort_values('prb_mean', ascending=False).reset_index(drop=True)
cell_ranked['cell_rank'] = cell_ranked.index

df = df_filtered.merge(cell_ranked[['EUTRANCELLFDD','cell_rank']], on='EUTRANCELLFDD', how='left')

cong = df[df['DL_PRB_UTI'] >=80]
normal = df[df['DL_PRB_UTI'] < 80]


fig, ax = plt.subplots(figsize=(13, 7))
fig.patch.set_facecolor('#FAFAFA')
ax.set_facecolor('#F7F6F2')
ax.grid(True, color='white', linewidth=0.8, zorder=0)

ax.scatter(normal['cell_rank'], normal['DL_PRB_UTI'],
           c='#378ADD', s=6, alpha=.25, linewidths=0,
           zorder=2, rasterized=True)
ax.scatter(cong['cell_rank'], cong['DL_PRB_UTI'],
           c='#E24B4A', s=14, alpha=0.65, linewidths=0,
           zorder=3, rasterized=True)
means_sorted = cell_ranked.sort_values('cell_rank')
ax.plot(means_sorted['cell_rank'], means_sorted['prb_mean'],
        color='#BA7517', linewidth=2.8, zorder=4, solid_capstyle='round')
ax.scatter(means_sorted['cell_rank'], means_sorted['prb_mean'],
           c='#EF9F27', s=18, zorder=5, linewidths=0)
ax.axhline(80, color='#E24B4A', linewidth=1.0, linestyle='--', alpha=0.7, zorder=1)
ax.axhline(60, color='#EF9F27', linewidth=1.0, linestyle='--', alpha=0.6, zorder=1)
ax.axhspan(80, 100, color='#E24B4A', alpha=0.05, zorder=1)
ax.axhspan(60, 80, color='#EF9F27', alpha=0.04, zorder=1)
ax.text(df['cell_rank'].max() * 0.72, 81.5,
        'CRITICAL >= 80', fontsize=8.5, color='#854F0B', alpha=0.85)
ax.text(df['cell_rank'].max() * 0.72, 61.5,
        'HIGH LOAD >= 60', fontsize=8.5, color='#854F0B', alpha=0.85)

#WORKS ABOVE

ax.set_title('DL PRB utilization - per cell scatter',
             fontsize=13, fontweight='normal', color='#2C2C2A', pad=10, loc='left')
ax.set_xlabel('Cell rank (sorted by mean PRB)', fontsize=10, color='#444441')
ax.set_ylabel('DL PRB utilization (%)', fontsize=10, color='#444441')
ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f'{int(v)}%'))
ax.set_ylim(0, 103)
ax.set_xlim(-10, df['cell_rank'].max() + 10)
ax.tick_params(labelsize=9, colors='#5F5E5A')
for spine in ax.spines.values():
  spine.set_edgecolor('#D3D1C7')

legend_handles = [
    mpatches.Patch(color='#E24B4A', label='Hourly readings >= 80 (congested)'),
    mpatches.Patch(color='#378ADD', label='Hourly readings , 80'),
    mpatches.Patch(color='#EF9F27', label='Cell mean'),
]
ax.legend(handles=legend_handles, fontsize=9, framealpha=0.92,
          edgecolor='#D3D1C7', loc='upper right')

plt.tight_layout()
plt.savefig('prb_scatter.png', dpi=150, bbox_inches='tight', facecolor='#FAFAFA')
plt.show()























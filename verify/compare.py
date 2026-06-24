#!/usr/bin/env python3
"""
Compare vendor output TXT with golden TXT and generate visual report.

Usage: python compare.py <vendor_output.txt> <golden.txt> [output_report.png]
Example: python compare.py porting/sine_1000Hz_amp1.txt golden/sine_1000Hz_amp1.txt report.png
"""

import sys
import numpy as np
import matplotlib.pyplot as plt
from scipy import signal

# Constants
FS = 44100  # Sample rate
BLOCK_SIZE = 32  # Frame size

# Thresholds (for cross-platform vendor validation)
MAX_ERROR_THRESHOLD = 1e-2  # Max absolute error (1% of full scale)
CORRELATION_THRESHOLD = 0.95  # Shape similarity (95%)
ERROR_INDEPENDENCE_THRESHOLD = 0.1  # Error should NOT correlate with signal


def read_floats(filename):
    """Read float values from text file (one per line)."""
    with open(filename, 'r') as f:
        return np.array([float(line.strip()) for line in f if line.strip()])


def calculate_snr(vendor, golden):
    """
    Calculate Signal-to-Noise Ratio in dB.

    SNR = 10 * log10(signal_power / noise_power)
    where noise = vendor - golden
    """
    signal_power = np.sum(golden ** 2)
    noise_power = np.sum((vendor - golden) ** 2)
    if noise_power < 1e-20:
        return 999.0
    return 10.0 * np.log10(signal_power / noise_power)


def calculate_max_error(vendor, golden):
    """
    Calculate maximum absolute error.

    max_error = max(|vendor[i] - golden[i]|)
    """
    return np.max(np.abs(vendor - golden))


def calculate_correlation(vendor, golden):
    """
    Calculate Pearson correlation coefficient.

    r = Σ((x-x̄)(y-ȳ)) / √(Σ(x-x̄)² × Σ(y-ȳ)²)

    1.0 = perfect match
    0.9999+ = excellent
    < 0.99 = something wrong
    """
    return np.corrcoef(vendor, golden)[0, 1]


def calculate_error_independence(diff, golden):
    """
    Check if error is independent of signal (noise-like) or correlated (algorithm error).

    Returns correlation between diff and golden.

    < 0.1 = error is noise-like (GOOD - float precision)
    > 0.5 = error correlates with signal (BAD - algorithm error)
    """
    # Handle edge case: if diff is all zeros (perfect match), return 0
    if np.std(diff) < 1e-20:
        return 0.0
    return abs(np.corrcoef(diff, golden)[0, 1])


def calculate_rms(data):
    """Calculate RMS value."""
    return np.sqrt(np.mean(data ** 2))


def evaluate_metrics(max_err, correlation, error_indep):
    """
    Evaluate metrics against thresholds.
    Returns dict with pass/fail status for color coding (green/red).
    No overall pass/fail - just indicators for discussion.
    """
    return {
        'max_error': {
            'value': max_err,
            'threshold': MAX_ERROR_THRESHOLD,
            'ok': max_err <= MAX_ERROR_THRESHOLD,
        },
        'correlation': {
            'value': correlation,
            'threshold': CORRELATION_THRESHOLD,
            'ok': correlation >= CORRELATION_THRESHOLD,
        },
        'error_independence': {
            'value': error_indep,
            'threshold': ERROR_INDEPENDENCE_THRESHOLD,
            'ok': error_indep <= ERROR_INDEPENDENCE_THRESHOLD,
        }
    }


def generate_report(vendor_file, golden_file, output_file=None):
    """Generate visual comparison report."""

    # Read data
    vendor = read_floats(vendor_file)
    golden = read_floats(golden_file)

    if len(vendor) != len(golden):
        print(f"ERROR: Length mismatch! Porting: {len(vendor)}, Golden: {len(golden)}")
        sys.exit(1)

    n_samples = len(golden)
    duration = n_samples / FS
    diff = vendor - golden

    # Calculate all metrics
    snr = calculate_snr(vendor, golden)
    max_err = calculate_max_error(vendor, golden)
    correlation = calculate_correlation(vendor, golden)
    error_indep = calculate_error_independence(diff, golden)
    rms_golden = calculate_rms(golden)
    rms_vendor = calculate_rms(vendor)
    rms_diff = calculate_rms(diff)

    # Evaluate metrics (color coding only, no overall pass/fail)
    results = evaluate_metrics(max_err, correlation, error_indep)

    # Time axis
    t = np.arange(n_samples) / FS

    # Create figure with subplots
    fig = plt.figure(figsize=(16, 12))
    fig.suptitle(f'DSP Validation Report\n'
                 f'Porting: {vendor_file} vs Golden: {golden_file}',
                 fontsize=14, fontweight='bold')

    # --- Row 1: Time Domain ---
    ax1 = fig.add_subplot(3, 3, 1)
    ax1.plot(t, golden, 'b-', linewidth=0.5)
    ax1.set_title('Golden - Time Domain')
    ax1.set_xlabel('Time (s)')
    ax1.set_ylabel('Amplitude')
    ax1.set_xlim([0, duration])
    ax1.grid(True, alpha=0.3)

    ax2 = fig.add_subplot(3, 3, 2)
    ax2.plot(t, vendor, 'g-', linewidth=0.5)
    ax2.set_title('Porting - Time Domain')
    ax2.set_xlabel('Time (s)')
    ax2.set_ylabel('Amplitude')
    ax2.set_xlim([0, duration])
    ax2.grid(True, alpha=0.3)

    ax3 = fig.add_subplot(3, 3, 3)
    ax3.plot(t, diff, 'r-', linewidth=0.5)
    ax3.set_title('Difference (Porting - Golden)')
    ax3.set_xlabel('Time (s)')
    ax3.set_ylabel('Amplitude')
    ax3.set_xlim([0, duration])
    ax3.grid(True, alpha=0.3)

    # --- Row 2: Frequency Domain ---
    n_fft = min(8192, n_samples)
    freq = np.fft.rfftfreq(n_fft, 1/FS)

    golden_fft = np.abs(np.fft.rfft(golden[:n_fft])) / n_fft
    vendor_fft = np.abs(np.fft.rfft(vendor[:n_fft])) / n_fft
    diff_fft = np.abs(np.fft.rfft(diff[:n_fft])) / n_fft

    golden_db = 20 * np.log10(np.maximum(golden_fft, 1e-10))
    vendor_db = 20 * np.log10(np.maximum(vendor_fft, 1e-10))
    diff_db = 20 * np.log10(np.maximum(diff_fft, 1e-10))

    ax4 = fig.add_subplot(3, 3, 4)
    ax4.semilogx(freq[1:], golden_db[1:], 'b-', linewidth=0.8)
    ax4.set_title('Golden - Frequency Spectrum')
    ax4.set_xlabel('Frequency (Hz)')
    ax4.set_ylabel('Magnitude (dB)')
    ax4.set_xlim([20, FS/2])
    ax4.set_ylim([-120, 0])
    ax4.grid(True, alpha=0.3, which='both')

    ax5 = fig.add_subplot(3, 3, 5)
    ax5.semilogx(freq[1:], vendor_db[1:], 'g-', linewidth=0.8)
    ax5.set_title('Porting - Frequency Spectrum')
    ax5.set_xlabel('Frequency (Hz)')
    ax5.set_ylabel('Magnitude (dB)')
    ax5.set_xlim([20, FS/2])
    ax5.set_ylim([-120, 0])
    ax5.grid(True, alpha=0.3, which='both')

    ax6 = fig.add_subplot(3, 3, 6)
    ax6.semilogx(freq[1:], diff_db[1:], 'r-', linewidth=0.8)
    ax6.set_title('Difference - Frequency Spectrum')
    ax6.set_xlabel('Frequency (Hz)')
    ax6.set_ylabel('Magnitude (dB)')
    ax6.set_xlim([20, FS/2])
    ax6.set_ylim([-120, 0])
    ax6.grid(True, alpha=0.3, which='both')

    # --- Row 3: Spectrograms and Metrics ---
    nperseg = 1024
    noverlap = 512

    ax7 = fig.add_subplot(3, 3, 7)
    f_spec, t_spec, Sxx_golden = signal.spectrogram(golden, FS, nperseg=nperseg, noverlap=noverlap)
    im1 = ax7.pcolormesh(t_spec, f_spec, 10*np.log10(Sxx_golden + 1e-10),
                         shading='gouraud', cmap='viridis', vmin=-100, vmax=0)
    ax7.set_title('Golden - Spectrogram')
    ax7.set_xlabel('Time (s)')
    ax7.set_ylabel('Frequency (Hz)')
    ax7.set_ylim([0, 10000])
    plt.colorbar(im1, ax=ax7, label='dB')

    ax8 = fig.add_subplot(3, 3, 8)
    f_spec, t_spec, Sxx_vendor = signal.spectrogram(vendor, FS, nperseg=nperseg, noverlap=noverlap)
    im2 = ax8.pcolormesh(t_spec, f_spec, 10*np.log10(Sxx_vendor + 1e-10),
                         shading='gouraud', cmap='viridis', vmin=-100, vmax=0)
    ax8.set_title('Porting - Spectrogram')
    ax8.set_xlabel('Time (s)')
    ax8.set_ylabel('Frequency (Hz)')
    ax8.set_ylim([0, 10000])
    plt.colorbar(im2, ax=ax8, label='dB')

    # Metrics box
    ax9 = fig.add_subplot(3, 3, 9)
    ax9.axis('off')

    # All text in one block to avoid overlap
    me_color = 'green' if results['max_error']['ok'] else 'red'
    corr_color = 'green' if results['correlation']['ok'] else 'red'
    ei_color = 'green' if results['error_independence']['ok'] else 'red'

    # Configuration section
    ax9.text(0.05, 0.95, "Configuration", fontsize=10, fontweight='bold',
             transform=ax9.transAxes, fontfamily='monospace')
    ax9.text(0.05, 0.90, f"Sample Rate:   {FS} Hz", fontsize=9,
             transform=ax9.transAxes, fontfamily='monospace')
    ax9.text(0.05, 0.85, f"Block Size:    {BLOCK_SIZE} samples", fontsize=9,
             transform=ax9.transAxes, fontfamily='monospace')
    ax9.text(0.05, 0.80, f"Total Samples: {n_samples}", fontsize=9,
             transform=ax9.transAxes, fontfamily='monospace')
    ax9.text(0.05, 0.75, f"Duration:      {duration:.3f} s", fontsize=9,
             transform=ax9.transAxes, fontfamily='monospace')

    # Metrics section (color coded)
    ax9.text(0.05, 0.65, "Metrics (threshold)", fontsize=10, fontweight='bold',
             transform=ax9.transAxes, fontfamily='monospace')
    ax9.text(0.05, 0.58, f"Max Error:    {max_err:.2e} (≤{MAX_ERROR_THRESHOLD:.0e})",
             transform=ax9.transAxes, fontsize=9, fontfamily='monospace', color=me_color)
    ax9.text(0.05, 0.52, f"Correlation:  {correlation:.6f} (≥{CORRELATION_THRESHOLD})",
             transform=ax9.transAxes, fontsize=9, fontfamily='monospace', color=corr_color)
    ax9.text(0.05, 0.46, f"Error Indep:  {error_indep:.4f} (≤{ERROR_INDEPENDENCE_THRESHOLD})",
             transform=ax9.transAxes, fontsize=9, fontfamily='monospace', color=ei_color)

    # Info section
    ax9.text(0.05, 0.36, "Info", fontsize=10, fontweight='bold',
             transform=ax9.transAxes, fontfamily='monospace')
    ax9.text(0.05, 0.29, f"SNR:          {snr:.2f} dB", fontsize=9,
             transform=ax9.transAxes, fontfamily='monospace')
    ax9.text(0.05, 0.23, f"RMS Golden:   {rms_golden:.4f}", fontsize=9,
             transform=ax9.transAxes, fontfamily='monospace')
    ax9.text(0.05, 0.17, f"RMS Porting:  {rms_vendor:.4f}", fontsize=9,
             transform=ax9.transAxes, fontfamily='monospace')
    ax9.text(0.05, 0.11, f"RMS Diff:     {rms_diff:.2e}", fontsize=9,
             transform=ax9.transAxes, fontfamily='monospace')

    plt.tight_layout()

    # Save or show
    if output_file:
        plt.savefig(output_file, dpi=150, bbox_inches='tight')
        print(f"Report saved: {output_file}")
    else:
        plt.show()

    # Print summary to console
    def status_mark(ok):
        return "✓" if ok else "✗"

    print(f"\n{'='*60}")
    print(f"DSP Validation Summary")
    print(f"{'='*60}")
    print(f"Porting: {vendor_file}")
    print(f"Golden: {golden_file}")
    print(f"{'─'*60}")
    print(f"Sample Rate:   {FS} Hz")
    print(f"Block Size:    {BLOCK_SIZE} samples")
    print(f"Samples:       {n_samples}")
    print(f"Duration:      {duration:.3f} s")
    print(f"{'─'*60}")
    print(f"{'Metric':<20} {'Value':>15} {'Threshold':>15} {'Status':>6}")
    print(f"{'─'*60}")
    print(f"{'Max Error':<20} {max_err:>15.2e} {'<= ' + str(MAX_ERROR_THRESHOLD):>14} {status_mark(results['max_error']['ok']):>6}")
    print(f"{'Correlation':<20} {correlation:>15.6f} {'>= ' + str(CORRELATION_THRESHOLD):>14} {status_mark(results['correlation']['ok']):>6}")
    print(f"{'Error Independence':<20} {error_indep:>15.4f} {'<= ' + str(ERROR_INDEPENDENCE_THRESHOLD):>14} {status_mark(results['error_independence']['ok']):>6}")
    print(f"{'─'*60}")
    print(f"{'SNR (info)':<20} {snr:>14.2f} dB")
    print(f"{'='*60}\n")


def main():
    if len(sys.argv) < 3:
        print(f"Usage: {sys.argv[0]} <porting_output.txt> <golden.txt> [output_report.png]")
        print(f"Example: {sys.argv[0]} porting/sine_1000Hz_amp1.txt golden/sine_1000Hz_amp1.txt report.png")
        print(f"\nPass/Fail Thresholds:")
        print(f"  Max Error:          <= {MAX_ERROR_THRESHOLD} (no large spikes)")
        print(f"  Correlation:        >= {CORRELATION_THRESHOLD} (shape matches)")
        print(f"  Error Independence: <= {ERROR_INDEPENDENCE_THRESHOLD} (error is noise-like)")
        sys.exit(1)

    vendor_file = sys.argv[1]
    golden_file = sys.argv[2]
    output_file = sys.argv[3] if len(sys.argv) > 3 else None

    generate_report(vendor_file, golden_file, output_file)


if __name__ == "__main__":
    main()

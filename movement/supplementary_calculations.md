# Supplementary Material: Movement Feature Extraction Calculations

## Overview

This document describes the computational methods used to extract motor synchronization and movement features from accelerometer data. The analysis pipeline processes 3-axis accelerometer data collected during rhythmic stimuli (musical excerpts or metronome sequences) and self-paced (silence) conditions.

---

## 1. Data Preprocessing

### 1.1 Upsampling

Accelerometer data is resampled to a uniform sampling rate of 100 Hz using linear interpolation, since raw accelerometer data from mobile devices is often irregularly sampled.

**Definition:**

Given raw accelerometer samples at times $t_1, t_2, ..., t_n$ with signals $\mathbf{x}_1, \mathbf{x}_2, ..., \mathbf{x}_n$ (where each $\mathbf{x}_i \in \mathbb{R}^3$ for the three axes), a uniform time grid is created:

$$
t_{\text{uniform}} = t_1, t_1 + \Delta t, t_1 + 2\Delta t, ..., t_n
$$

where $\Delta t = 10$ ms (corresponding to 100 Hz). Values are linearly interpolated onto this grid.

### 1.2 Tempo-Based Segmentation

For stimuli containing tempo changes, accelerometer data is segmented into distinct windows based on the timing of tempo transitions. Given accelerometer samples with timestamps $T = \{t_1, t_2, ..., t_n\}$ and tempo change points $C = \{c_1, c_2, ..., c_m\}$, the data is partitioned into $m + 1$ windows:

$$
W_1 = \{t \in T : t \leq c_1\}
$$

$$
W_i = \{t \in T : c_{i-1} < t \leq c_i\} \quad \text{for } i = 2, ..., m
$$

$$
W_{m+1} = \{t \in T : t > c_m\}
$$

### 1.3 Principal Component Analysis (PCA)

To reduce the three-dimensional accelerometer signal to a single representative time series, PCA is applied and the first principal component is extracted.

**Definition:**

Given the accelerometer matrix $\mathbf{A} \in \mathbb{R}^{N \times 3}$ (with columns for x, y, z axes), the covariance matrix is computed:

$$
\mathbf{C} = \frac{1}{N-1} (\mathbf{A} - \bar{\mathbf{A}})^T (\mathbf{A} - \bar{\mathbf{A}})
$$

The eigenvectors $\mathbf{v}_1, \mathbf{v}_2, \mathbf{v}_3$ are computed and ordered by decreasing eigenvalue. The first principal component is:

$$
\text{PC}_1 = (\mathbf{A} - \bar{\mathbf{A}}) \cdot \mathbf{v}_1
$$

**Interpretation:** The first principal component captures the dominant axis of movement variability, providing a scalar representation of the overall movement pattern.

---

## 2. Feature Calculations

### 2.1 Root Mean Square (RMS)

RMS quantifies the overall magnitude of movement activity.

**Definition:**

Given accelerometer values $(x_1, x_2, ..., x_N)$ from the first axis of the upsampled data, the RMS is computed as:

$$
\text{RMS} = \sqrt{\frac{1}{N} \sum_{i=1}^{N} x_i^2}
$$

**Interpretation:** Higher RMS values indicate greater movement intensity. This metric captures the overall energy of movement regardless of its temporal structure.

**Units:** acceleration units (m/s² or g, depending on device calibration)

---

### 2.2 Tempo Estimation (Period Value)

The performed tempo is estimated by finding the period of maximum autocorrelation in the first principal component.

**Definition:**

Given the first principal component time series $\text{PC}_1 = \{p_1, p_2, ..., p_N\}$, the autocorrelation function is computed:

$$
R(\tau) = \sum_{i=1}^{N-\tau} p_i \cdot p_{i+\tau}
$$

To exclude unrealistically fast tempos (> 300 BPM), lags corresponding to periods less than 200 ms are skipped. The first significant peak in the autocorrelation is found:

$$
\tau^* = \underset{\tau > \tau_{\min}}{\arg\max} \, R(\tau)
$$

where $\tau_{\min} = \lceil 200 \cdot f_s / 1000 \rceil$ samples (20 samples at 100 Hz).

The estimated tempo is then:

$$
\text{BPM} = \frac{60000}{\tau^* \cdot \Delta t}
$$

where $\Delta t = 10$ ms is the sampling interval.

**Units:** beats per minute (BPM)

---

### 2.3 Periodicity Strength

Periodicity strength quantifies how rhythmically regular the movement pattern is.

**Definition:**

Using the autocorrelation function $R(\tau)$ of the first principal component, peaks at non-zero lags are identified. The periodicity strength is the ratio of the maximum non-zero-lag peak to the zero-lag autocorrelation:

$$
\text{Periodicity Strength} = \frac{\max_{\tau > 0} R(\tau)}{R(0)}
$$

**Interpretation:**
- Values close to 1 indicate highly periodic, rhythmic movement
- Values close to 0 indicate aperiodic, irregular movement

**Units:** dimensionless ratio, range $[0, 1]$

---

### 2.4 Effective Dimensionality (ED)

Effective dimensionality measures the complexity of movement by quantifying how many independent dimensions are actively used.

**Definition:**

Given the covariance matrix $\mathbf{C}$ of the 3-axis accelerometer data, eigenvalues $\lambda_1, \lambda_2, \lambda_3$ are computed. The normalized eigenvalues are:

$$
\hat{\lambda}_j = \frac{\lambda_j}{\sum_{k=1}^{3} \lambda_k}
$$

The effective dimensionality is computed using the productory formula:

$$
\text{ED} = \prod_{j=1}^{3} \hat{\lambda}_j^{-\hat{\lambda}_j}
$$

**Interpretation:**
- $\text{ED} \approx 1$: Movement is predominantly in one direction (linear)
- $\text{ED} \approx 2$: Movement spans a 2D plane
- $\text{ED} \approx 3$: Movement is distributed across all three spatial dimensions

**Units:** dimensionless, range $[1, 3]$

---

### 2.5 Phase Consistency (Synchronization)

Phase consistency measures how consistently movement phases align with stimulus beat times, adapted for circular/phase-based analysis across multiple metric levels.

#### 2.5.1 Bandpass Filtering

The first principal component is bandpass filtered around the stimulus tempo $f_0 = \text{BPM}/60$ Hz with ±20% bandwidth:

$$
f_{\text{low}} = f_0 - 0.2 \cdot f_0, \quad f_{\text{high}} = f_0 + 0.2 \cdot f_0
$$

A 2nd-order Butterworth bandpass filter is applied.

#### 2.5.2 Instantaneous Phase Extraction

The Hilbert transform is applied to extract the instantaneous phase:

$$
\tilde{z}(t) = \text{PC}_1^{\text{filtered}}(t) + i \cdot \mathcal{H}\{\text{PC}_1^{\text{filtered}}(t)\}
$$

$$
\phi(t) = \arg(\tilde{z}(t))
$$

#### 2.5.3 Metric Level Computation

Phase consistency is computed at three metric levels:
- **Half metric:** Beat times downsampled by factor of 2
- **Original metric:** Beat times as annotated
- **Double metric:** Beat times interpolated to double frequency

#### 2.5.4 Phase Consistency Calculation

For each metric level with beat times $B = \{b_1, b_2, ..., b_M\}$, the phases at beat times are extracted: $\phi(b_1), \phi(b_2), ..., \phi(b_M)$.

The phase consistency (analogous to the Kuramoto order parameter) is:

$$
\text{Phase Consistency} = \left| \frac{1}{M} \sum_{k=1}^{M} e^{i \cdot \phi(b_k)} \right|
$$

**Interpretation:**
- Values close to 1 indicate consistent phase relationship between movement and beats
- Values close to 0 indicate no consistent phase relationship

**Units:** dimensionless, range $[0, 1]$

**Note:** Requires at least 10 seconds of data (1000 samples at 100 Hz) for reliable estimation.

---

### 2.6 Proportion of Synchronized Power

This metric quantifies what proportion of movement energy is concentrated around the beat frequency and its metric subdivisions.

**Definition:**

The power spectrum of the first principal component is computed via FFT:

$$
P(f) = |FFT(\text{PC}_1)|^2
$$

For each metric level (half, original, double tempo), the proportion of power within ±5% of that tempo is computed:

$$
\text{Prop}_{\text{level}} = \frac{\sum_{f \in [f_{\text{level}} \pm 5\%]} P(f)}{\sum_{f} P(f)}
$$

**Interpretation:** Higher values indicate that more movement energy is concentrated at the beat-related frequency, suggesting better entrainment to the rhythm.

**Units:** dimensionless ratio, range $[0, 1]$

---

## 3. Tempo Accuracy

Tempo accuracy measures how closely the performed movement tempo matches the stimulus tempo.

**Definition:**

Given the performed tempo $\text{BPM}_{\text{performed}}$ and the stimulus tempo $\text{BPM}_{\text{stim}}$, the closest metric level is identified:

$$
\text{BPM}_{\text{matched}} = \underset{x \in \{\frac{\text{BPM}_{\text{stim}}}{2}, \text{BPM}_{\text{stim}}, 2 \cdot \text{BPM}_{\text{stim}}\}}{\arg\min} |x - \text{BPM}_{\text{performed}}|
$$

The tempo accuracy is the absolute difference:

$$
\text{Tempo Accuracy} = |\text{BPM}_{\text{performed}} - \text{BPM}_{\text{matched}}|
$$

**Interpretation:** Lower values indicate better tempo matching. Values are averaged across all non-silence trials for each participant.

**Units:** beats per minute (BPM)

---

## 4. Special Handling for Self-Paced Conditions

For self-paced (silence) conditions where no external stimulus is present:

- **RMS, Tempo Estimation, Periodicity Strength, and Effective Dimensionality** are computed directly from the movement sequence without segmentation
- **Phase Consistency and Proportion of Synchronized Power** are not computed (set to NaN)
- **Metric level identification** is not applicable (set to NaN)

---

## 5. Output Variables

### 5.1 Raw Features (per segment)

| Variable | Description | Units |
|----------|-------------|-------|
| `rms` | Root mean square of movement | acceleration units |
| `periodVal` | Estimated performed tempo | BPM |
| `strength` | Periodicity strength | dimensionless [0,1] |
| `ed` | Effective dimensionality | dimensionless [1,3] |
| `phaseConsistency` | Phase consistency (3 metric levels) | dimensionless [0,1] |
| `proportion` | Proportion synchronized power (3 metric levels) | dimensionless [0,1] |

### 5.2 Aggregated Features (per participant)

| Variable | Description | Units |
|----------|-------------|-------|
| `tempo_accuracy` | Mean absolute tempo error | BPM |
| `avg_ed_freedance` | Mean effective dimensionality (free dance) | dimensionless |
| `avg_rms_freedance` | Mean RMS (free dance) | acceleration units |
| `avg_phase_sync` | Mean phase consistency (best metric level) | dimensionless |
| `avg_period_conf` | Mean periodicity strength | dimensionless |

---

## 6. References

- Burger, B., Thompson, M. R., Luck, G., Saarikallio, S., & Toiviainen, P. (2013). Influences of rhythm-and timbre-related musical features on characteristics of music-induced movement. *Frontiers in Psychology*, 4, 183.
- Toiviainen, P., Luck, G., & Thompson, M. R. (2010). Embodied meter: Hierarchical eigenmodes in music-induced movement. *Music Perception*, 28(1), 59-70.
- Kuramoto, Y. (1984). Chemical Oscillations, Waves, and Turbulence. Springer-Verlag.
- Eerola, T., Luck, G., & Toiviainen, P. (2006). An investigation of pre-schoolers' corporeal synchronization with music. In *Proceedings of the 9th International Conference on Music Perception and Cognition* (pp. 472-476).

---

## Implementation Notes

- All accelerometer data is resampled to 100 Hz before analysis
- Beat times from annotation files are converted from seconds to milliseconds (×1000)
- Analyses are performed separately for each tempo segment within a trial
- Three tempo segments are expected per non-silence trial (corresponding to tempo changes)
- Phase consistency requires at least 10 seconds of data for reliable estimation
- The first principal component is used for tempo-related analyses to reduce dimensionality while preserving dominant movement patterns

/*
 * Filter stage to paste into roomprint.c (replaces filterBlock and the two SAI Rx callbacks).
 * Needs: CMSIS-DSP linked in CubeIDE, and data/filter/filter_coeffs.h copied into the project.
 *
 * ASSUMPTION TO CHECK FIRST: each int32 word in rxBuf/txBuf holds one 24-bit sample in the low
 * 24 bits (SAI DataSize 24 in a 32-bit slot), interleaved L, R, L, R. If the passthrough works by
 * copying words, step 1 below proves the conversion: with FILTER_ENABLE 0 the output must sound
 * and measure identical to the plain passthrough. If it doesn't, the sample format differs; adjust
 * s24_to_f / f_to_s24 before enabling the filter.
 *
 * Bring-up order:
 *   1. FILTER_ENABLE 0  -> conversion round trip only. Loopback must be flat (same as passthrough).
 *   2. FILTER_ENABLE 1  -> play data/filter/test_input_48k.wav through the board, record the output,
 *      compare to data/filter/expected_output_48k.wav (or deconvolve the sweep part and compare
 *      with the design response in figures/design_sections.png).
 *   3. Time arm_biquad_cascade_df1_f32 (DWT->CYCCNT or a GPIO toggle). Budget per half buffer is
 *      256 frames / 48 kHz = 5.33 ms; 3 stages x 2 channels should take well under 1% of it.
 */
#include "arm_math.h"
#include "filter_coeffs.h"

#define FILTER_ENABLE    1
#define BUF_WORDS        1024              /* rxBuf/txBuf length (int32 words)            */
#define HALF_WORDS       (BUF_WORDS/2)     /* 512 words per DMA half                       */
#define FRAMES_PER_HALF  (HALF_WORDS/2)    /* 256 stereo frames per half                   */

static arm_biquad_casd_df1_inst_f32 biqL, biqR;
static float32_t stateL[4*FILTER_NUM_STAGES], stateR[4*FILTER_NUM_STAGES];
static float32_t inL[FRAMES_PER_HALF], inR[FRAMES_PER_HALF], outL[FRAMES_PER_HALF], outR[FRAMES_PER_HALF];

void Filter_Init(void)   /* call once in RP_Init(), before starting the SAI DMA */
{
    arm_biquad_cascade_df1_init_f32(&biqL, FILTER_NUM_STAGES, (float32_t *)filterCoeffs, stateL);
    arm_biquad_cascade_df1_init_f32(&biqR, FILTER_NUM_STAGES, (float32_t *)filterCoeffs, stateR);
}

static inline float32_t s24_to_f(int32_t w)          /* low 24 bits, sign-extended, -> [-1, 1) */
{
    return (float32_t)(((int32_t)((uint32_t)w << 8)) >> 8) * (1.0f/8388608.0f);
}

static inline int32_t f_to_s24(float32_t x)          /* [-1, 1) -> 24-bit in the low bits, clipped */
{
    if (x >  0.99999988f) x =  0.99999988f;
    if (x < -1.0f)        x = -1.0f;
    return ((int32_t)(x * 8388608.0f)) & 0x00FFFFFF;
}

/* Replaces the passthrough filterBlock(). Call with (0, 512) and (512, 1024). */
void filterBlock(uint16_t start, uint16_t stop)
{
    uint16_t n = (stop - start)/2;                   /* stereo frames in this half */
    SCB_InvalidateDCache_by_Addr((uint32_t*)&rxBuf[start], (stop-start)*4);

    for (uint16_t i = 0; i < n; i++) {
        inL[i] = s24_to_f(rxBuf[start + 2*i]);
        inR[i] = s24_to_f(rxBuf[start + 2*i + 1]);
    }
#if FILTER_ENABLE
    arm_biquad_cascade_df1_f32(&biqL, inL, outL, n);
    arm_biquad_cascade_df1_f32(&biqR, inR, outR, n);
#else
    memcpy(outL, inL, n*sizeof(float32_t));
    memcpy(outR, inR, n*sizeof(float32_t));
#endif
    for (uint16_t i = 0; i < n; i++) {
        txBuf[start + 2*i]     = f_to_s24(outL[i]);
        txBuf[start + 2*i + 1] = f_to_s24(outR[i]);
    }
    blockCount++;
    SCB_CleanDCache_by_Addr((uint32_t*)&txBuf[start], (stop-start)*4);
}

/* Callbacks: the halves must match the DMA length (1024 words). The current code uses 0-500
 * and 500-1000, which leaves words 1000-1023 unwritten and misaligns the halves. */
void HAL_SAI_RxHalfCpltCallback(SAI_HandleTypeDef *hsai) { if (hsai->Instance == SAI1_Block_B) filterBlock(0, HALF_WORDS); }
void HAL_SAI_RxCpltCallback(SAI_HandleTypeDef *hsai)     { if (hsai->Instance == SAI1_Block_B) filterBlock(HALF_WORDS, BUF_WORDS); }

/*
 * ROOMPRINT: Custom Audio Filter by Henry McManus
 * ------------------------------------------------------------
 * PCM1808 (24-bit ADC) -> SAI1_B (RX) ->
 * filter block: biquad cascade on half buffer
 * -> SAI1_A (TX) -> PCM5102A (24-bit DAC)
 *
 * SAI is 48kHz I2S interface for Audio
 * Implements Task5.3 circular DMA with half/complete callback
 *
 * Buffer size is based on latency, w respect to DJ playback (currently ~11ms)
 * Biquad coefficients determined in MATLAB
 *
 * BRING UP:
 * 		1 Audio passthrough: config and test PCM peripherals
 * 		2 Final Design: implement Biquads
 *
 * Safety Features:
 * 		1 Watchdog (classic HAL IWDG independent watchdog timer)
 * 		2 DPDT Bypass switch (toggles signal path to include/exclude RP) in case of critical failure
 */

#include "init.h"
#include <stdio.h>
#include <stdlib.h>
#include <stdbool.h>
#include <string.h>
#include "filter_coeffs.h"

//project functions
void RP_Init(void);
void Watchdog_Init(void);
void feedDog(void);
void Mute(void);
void Unmute(void);
void Fault(void);
bool getWDGR(void);

//filter function prototype
void filterBlock(uint16_t start, uint16_t stop);

extern SAI_HandleTypeDef hsaiA;		// async TX -> PCM5102A
extern SAI_HandleTypeDef hsaiB;		// sync RX <- PCM1808

volatile uint32_t blockCount = 0;
volatile bool saiError = false;
volatile uint32_t saiErrCode = 0;
volatile bool muted = true;

// buffer size is factor of 32 in order to properly manage cache blocks (32 bit)
// 32 bit alignment attribute forces cache blocks to start on edge of cache line (allows invalidate/clean to run)
int32_t rxBuf[1024] __attribute__((aligned(32)));
int32_t txBuf[1024] __attribute__((aligned(32)));


//Create a struct which stores history of each stage as: x[n-1], x[n-2], y[n-1], y[n-2]
typedef struct { double x1, x2, y1, y2; } StageHistory;
//creates an array of stage histories, 2 is for L and R, and one column for each filter stage
static StageHistory hist[2][FILTER_NUM_STAGES];

static inline double cascadeDF1(double x, StageHistory *s) {
	for (int k = 0; k < FILTER_NUM_STAGES; k++) {

		//
		const double *c = &filterCoeffs[5 * k];

		//Apply coefficients to recent and current samples
		double y = c[0]*x + c[1]*s[k].x1 + c[2]*s[k].x2 + c[3]*s[k].y1 + c[4]*s[k].y2;

		//shift histories
		s[k].x2 = s[k].x1;
		s[k].x1 = x;
		s[k].y2 = s[k].y1;
		s[k].y1 = y;

		//pass out y signal as y only defined in loop
		x = y;
	}
	return x;
}


int main(void) {
	Sys_Init();
	RP_Init();

	printf("\033[2J\033[H\r\nRoomPrint boot%s\r\n", getWDGR() ? " (after WATCHDOG reset)" : "");

	//Clean buffers
	memset(rxBuf, 0, sizeof rxBuf);
	memset(txBuf, 0, sizeof txBuf);

	//Not covered in class, guards from mem hazards caused by stale read or dirty write
	//cache is cleaned so that RAM is set all 0 rather than just last boots data,
	//possibly an over-cautious inclusion
	SCB_CleanDCache_by_Addr((uint32_t*)rxBuf, sizeof rxBuf);
	SCB_CleanDCache_by_Addr((uint32_t*)txBuf, sizeof txBuf);

	//Start SAI blocks, B has to go first as A generates signals and B must be ready
	//to receive on start to avoid mismatching frames
	if (HAL_SAI_Receive_DMA(&hsaiB, (uint8_t*)rxBuf, 1024) != HAL_OK)
		Fault();

	if (HAL_SAI_Transmit_DMA(&hsaiA, (uint8_t*)txBuf, 1024) != HAL_OK)
		Fault();

	//Dog stuff
	Watchdog_Init();
	uint32_t lastCount = 0;

	while(1){
		//This seems useless, but since blockCount is volatile it could change between
		//if condition check the updating of last count
		uint32_t count = blockCount;

		//Confirm big dog status
		printf("\033[4;1HBlockCount: %lu", count);

		//More Dog stuff
		if(count != lastCount){
			feedDog();
			lastCount = count;
		}

		//Error handling for debug
		if(saiError){
			Mute();
			printf("SAI error 0x%08lX -> reset triggered\r\n", (unsigned long)saiErrCode);
			NVIC_SystemReset();
		}

		//"Warm up" allows first set of values to reach DAC before being unmuted, 50 blocks = ~267ms >> ~11ms delay
		if (muted && count >= 50) {
			Unmute();
			muted = false;
			printf("Audio running\n\r");
		}
	}
}

//Filtering of half DMA buffer, start and stop use indices to control buffer halves
void filterBlock(uint16_t start, uint16_t stop){

	//Receive cache is invalidated so that next receive to these indices comes directly from RAM
	//safe because RX DMA stream will be in the other half of the buffer
	SCB_InvalidateDCache_by_Addr((uint32_t*)&rxBuf[start], (stop-start) * 4);

	for(uint16_t i = start; i < stop; i++){
		//txBuf[i] = rxBuf[i];   leftover passthrough code (used in bring up)

		//The following lines process each sample for 4 or 5 stage biquad, 5 stage needs -6db
		//as this provides headroom to bring bass levels up +6db
		//both need division by 2^31 to convert to float in range [-1, 1]

		double y = cascadeDF1(rxBuf[i] / 2147483648.0, hist[i & 1]);
		//double y = cascadeDF1(rxBuf[i] / 2147483648.0 * 0.5032, hist[i & 1]);

		//Bounds control
		if (y > 1.0)
			y = 1.0;
		else if (y < -1.0)
			y = -1.0;

		//Bring back to int32 via multiplication by 2^31 to format as expected of PCM5102A
		txBuf[i] = (int32_t)(y * 2147483647.0);
	}

	//Transfer cache is cleaned after transfer to set RAM to new tx values
	//again safe because the TX DMA stream will be in other half of buffer
	SCB_CleanDCache_by_Addr((uint32_t*)&txBuf[start], (stop-start) * 4);
	blockCount++;
}

void HAL_SAI_RxHalfCpltCallback(SAI_HandleTypeDef *hsai) {
	if (hsai->Instance == SAI1_Block_B)
		filterBlock(0,512);
}

void HAL_SAI_RxCpltCallback(SAI_HandleTypeDef *hsai) {
	if (hsai->Instance == SAI1_Block_B)
		filterBlock(512,1024);
}

void HAL_SAI_ErrorCallback(SAI_HandleTypeDef *hsai) {
	Mute();
	saiErrCode = hsai->ErrorCode;
	saiError = true;
}

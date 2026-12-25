#include "init.h"
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>

//project functions
void Capture(void);
void consumeHalf(uint32_t offset);

//Pointer to the first address of SDRAM
#define recBuf ((int32_t *)SDRAM_DEVICE_ADDR)

volatile uint32_t recIdx, recLen;
volatile bool recording = false;
volatile uint8_t halfFlags, fullFlags;

//One ping-pong DMA buffer per mic, length is 2 halves of 512 samples
//32 bit alignment attribute forces each buffer to start on the edge of a cache line (same as main RP code)
int32_t dmaBuf[4][2 * HALF_LEN] __attribute__((aligned(32)));


int main(void) {
	Sys_Init();

	printf("\r\nRoomPrint capture: send any key to record %lu s\r\n", (unsigned long)CAPTURE_SECONDS);

	while(1){
		//Wait for any char from the PC (capture_wav.py sends 'C') then start capture
		uart_getchar(&USB_UART, 0);
		Capture();
	}
}

//Record into SDRAM, then send the recording to the PC
void Capture(void){

	//Sample rate comes from the clock settings in rp_config.h, 49.14MHz / 16 / 64 = 47,991Hz
	uint32_t fs = AUDIO_CLK_HZ / (CKOUT_DIV * FOSR);
	recLen = fs * CAPTURE_SECONDS;
	recIdx = 0;
	halfFlags = fullFlags = 0;
	recording = true;

	//Filters are armed in reverse order, 1-3 are synced to 0 so must already be
	//waiting when 0's software trigger starts all four
	for(int i = 3; i >= 0; i--){
		if (HAL_DFSDM_FilterRegularStart_DMA(&hFilt[i], dmaBuf[i], 2 * HALF_LEN) != HAL_OK)
			recording = false;
	}

	//DMA callbacks fill recBuf, recording is cleared once recLen samples are stored
	while(recording);

	for(int i = 0; i < 4; i++)
		HAL_DFSDM_FilterRegularStop_DMA(&hFilt[i]);

	//Only way to get here without a full recording is a filter failing to start
	if(recIdx < recLen){
		printf("DFSDM start failed\r\n");
		return;
	}

	//Header lets capture_wav.py find the start of the data: "WAV0", sample rate, sample count
	//sent as little-endian words, which is already the Disco's byte order
	uint32_t hdr[3] = { 0x30564157u, fs, recLen };
	HAL_UART_Transmit(&USB_UART, (uint8_t *)hdr, sizeof(hdr), HAL_MAX_DELAY);

	//Samples are sent as the low 2 bytes of each int32 (16-bit), little-endian,
	//2KB at a time rather than one UART transmit per sample
	static uint8_t tx[2048];
	uint32_t k = 0;
	for(uint32_t i = 0; i < recLen; i++){
		int32_t s = recBuf[i];
		tx[k] = (uint8_t)s;
		k++;
		tx[k] = (uint8_t)(s >> 8);
		k++;

		//Send once full, or done
		if(k == sizeof(tx) || i == recLen - 1){
			HAL_UART_Transmit(&USB_UART, tx, (uint16_t)k, HAL_MAX_DELAY);
			k = 0;
		}
	}
}

//Averaging of half DMA buffer for all 4 mics, offset selects which half
void consumeHalf(uint32_t offset){
	if(!recording)
		return;

	//D cache ops for same reasons as RP filter uses
	for(int c = 0; c < 4; c++)
		SCB_InvalidateDCache_by_Addr((uint32_t*)&dmaBuf[c][offset], HALF_LEN * sizeof(int32_t));

	for(uint32_t i = offset; i < offset + HALF_LEN; i++){
		//DFSDM places its result in bits [31:8], so each mic is shifted down 8 before summing
		int32_t sum = (dmaBuf[0][i] >> 8) + (dmaBuf[1][i] >> 8)
		            + (dmaBuf[2][i] >> 8) + (dmaBuf[3][i] >> 8);

		//Average of the 4 mics, also lowers the mics' self noise by ~6dB
		recBuf[recIdx++] = sum / 4;

		//Stop once the full recording is stored
		if(recIdx >= recLen){
			recording = false;
			return;
		}
	}
}

//Each filter's DMA calls back separately, so each mic sets its bit in halfFlags
//and the half is only averaged once all 4 mics have filled it (0x0F)
void HAL_DFSDM_FilterRegConvHalfCpltCallback(DFSDM_Filter_HandleTypeDef *h) {
	halfFlags |= 1 << (h - hFilt);
	if(halfFlags == 0x0F){
		halfFlags = 0;
		consumeHalf(0);
	}
}

//Same as above for the second half of the buffers
void HAL_DFSDM_FilterRegConvCpltCallback(DFSDM_Filter_HandleTypeDef *h) {
	fullFlags |= 1 << (h - hFilt);
	if(fullFlags == 0x0F){
		fullFlags = 0;
		consumeHalf(HALF_LEN);
	}
}

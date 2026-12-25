#ifndef RP_CONFIG_H_
#define RP_CONFIG_H_

// Clocks
#define AUDIO_CLK_HZ   49142857		// audio clock set by Audio_Clock_Config()
#define CKOUT_DIV      16			// mic clock = AUDIO_CLK_HZ / CKOUT_DIV = 3.07 MHz

// Buffers
#define HALF_LEN       512	// samples per DMA half-buffer, per mic

// Capture parameters
#define CAPTURE_SECONDS 30 	// capture length (the RoomPrint sweep is 30 s)
#define FOSR            64 	// decimation: sample rate = mic clock / FOSR = 47,991 Hz
#define SINC_ORDER      DFSDM_FILTER_SINC3_ORDER
#define RIGHT_SHIFT     3	// channel right shift: 64^3 >> 3 = 2^15 = 16-bit full scale

#endif

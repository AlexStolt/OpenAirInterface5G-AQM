/*
 * Licensed to the OpenAirInterface (OAI) Software Alliance under one or more
 * contributor license agreements.  See the NOTICE file distributed with
 * this work for additional information regarding copyright ownership.
 * The OpenAirInterface Software Alliance licenses this file to You under
 * the OAI Public License, Version 1.1  (the "License"); you may not use this file
 * except in compliance with the License.
 * You may obtain a copy of the License at
 *
 *      http://www.openairinterface.org/?page_id=698
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 *-------------------------------------------------------------------------------
 * For more information about the OpenAirInterface (OAI) Software Alliance:
 *      contact@openairinterface.org
 */

#include "ran_func_slice.h"
#include "../../flexric/test/rnd/fill_rnd_data_slice.h"
#include <assert.h>
#include <sys/time.h>
#include <stdio.h>
#include "../../../../openair2/F1AP/drql_common.h"
#include "../../../../openair2/SDAP/nr_sdap/nr_sdap_sched.h"

bool read_slice_sm(void* data)
{
  assert(data != NULL);
//  assert(data->type == SLICE_STATS_V0);

  slice_ind_data_t* slice = (slice_ind_data_t*)data;
  fill_slice_ind_data(slice);

  return true;
}

void read_slice_setup_sm(void* data)
{
  assert(data != NULL);
//  assert(data->type == SLICE_AGENT_IF_E2_SETUP_ANS_V0 );

  assert(0 !=0 && "Not supported");
}

sm_ag_if_ans_t write_ctrl_slice_sm(void const* data){
  tx_limit_prediction_node_t *tx_limit_prediction_node;
  tx_actual_size_prediction_node_t *tx_actual_size_prediction_node;
  struct timeval tv;
  unsigned long current_time_in_microseconds;

  assert(data != NULL);
//  assert(data->type == SLICE_CTRL_REQ_V0);

  slice_ctrl_req_data_t const* slice_req_ctrl = (slice_ctrl_req_data_t const* ) data; // &data->slice_req_ctrl;
  slice_ctrl_msg_t const* msg = &slice_req_ctrl->msg;

  if(msg->type == SLICE_CTRL_SM_V0_ADD){
    printf("[E2 Agent]: SLICE CONTROL ADD rx\n");
  } else if (msg->type == SLICE_CTRL_SM_V0_DEL){
    printf("[E2 Agent]: DRQL SLICE CONTROL DEL rx\n");
    
    // TX Limit 
    if(msg->u.del_slice.dl[0] > 0){
      printf("[E2 Agent]: DRQL Limit Predictions Received\n");

      tx_limit_prediction_node = (tx_limit_prediction_node_t *) malloc(sizeof(tx_limit_prediction_node_t));
      assert(tx_limit_prediction_node != NULL);

      // Initialize
      tx_limit_prediction_node->index = 0;    
      tx_limit_prediction_node->predictions_length = msg->u.del_slice.len_dl - 1;
      tx_limit_prediction_node->predictions = (uint32_t *) malloc(tx_limit_prediction_node->predictions_length * sizeof(uint32_t));
      memcpy(tx_limit_prediction_node->predictions, msg->u.del_slice.dl + 1, tx_limit_prediction_node->predictions_length * sizeof(uint32_t));
      
      // Append to the End of the List (Connecting Pointers)
      tx_limit_prediction_node->nxt = NULL;
      pthread_mutex_lock(&sdap_rlc_prediction_list->tx_limit_predictions_mutex);    
      
      if(sdap_rlc_prediction_list->tx_limit_predictions_tail){
        tx_limit_prediction_node->prv = sdap_rlc_prediction_list->tx_limit_predictions_tail;
        sdap_rlc_prediction_list->tx_limit_predictions_tail->nxt = tx_limit_prediction_node; 
      }
      else {
        sdap_rlc_prediction_list->tx_limit_predictions_head = tx_limit_prediction_node;
        tx_limit_prediction_node->prv = NULL;
      }
      sdap_rlc_prediction_list->tx_limit_predictions_tail = tx_limit_prediction_node;
      
      // Get Current Time
      gettimeofday(&tv,NULL);
      current_time_in_microseconds = 1000000 * tv.tv_sec + tv.tv_usec;
      
      // Set a Timestamp
      tx_limit_prediction_node->timestamp_in_microseconds = current_time_in_microseconds;

      pthread_mutex_unlock(&sdap_rlc_prediction_list->tx_limit_predictions_mutex);
    }


    // TX Actual Size 
    else {
      printf("[E2 Agent]: DRQL Actual Size Predictions Received\n");

      tx_actual_size_prediction_node = (tx_actual_size_prediction_node_t *) malloc(sizeof(tx_actual_size_prediction_node_t));
      assert(tx_actual_size_prediction_node != NULL);

      // Initialize
      tx_actual_size_prediction_node->index = 0;
      tx_actual_size_prediction_node->predictions_length = msg->u.del_slice.len_dl - 1;
      tx_actual_size_prediction_node->predictions = (uint32_t *) malloc(tx_actual_size_prediction_node->predictions_length * sizeof(uint32_t));
      memcpy(tx_actual_size_prediction_node->predictions, msg->u.del_slice.dl + 1, tx_actual_size_prediction_node->predictions_length * sizeof(uint32_t));
    
      // Append to the End of the List (Connecting Pointers)
      tx_actual_size_prediction_node->nxt = NULL;
      pthread_mutex_lock(&sdap_rlc_prediction_list->tx_actual_size_predictions_mutex);  

      if(sdap_rlc_prediction_list->tx_actual_size_predictions_tail){
        tx_actual_size_prediction_node->prv = sdap_rlc_prediction_list->tx_actual_size_predictions_tail;
        sdap_rlc_prediction_list->tx_actual_size_predictions_tail->nxt = tx_actual_size_prediction_node; 
      }
      else {
        sdap_rlc_prediction_list->tx_actual_size_predictions_head = tx_actual_size_prediction_node;
        tx_actual_size_prediction_node->prv = NULL;
      }
      sdap_rlc_prediction_list->tx_actual_size_predictions_tail = tx_actual_size_prediction_node;
      
      // Get Current Time
      gettimeofday(&tv,NULL);
      current_time_in_microseconds = 1000000 * tv.tv_sec + tv.tv_usec;
      
      // Set a Timestamp
      tx_actual_size_prediction_node->timestamp_in_microseconds = current_time_in_microseconds;

      pthread_mutex_unlock(&sdap_rlc_prediction_list->tx_actual_size_predictions_mutex);
    }

  } else if (msg->type == SLICE_CTRL_SM_V0_UE_SLICE_ASSOC){
    printf("[E2 Agent]: SLICE CONTROL ASSOC rx\n");
  } else {
    assert(0!=0 && "Unknown msg_type!");
  }

  sm_ag_if_ans_t ans = {.type = CTRL_OUTCOME_SM_AG_IF_ANS_V0};
  ans.ctrl_out.type = SLICE_AGENT_IF_CTRL_ANS_V0;
  return ans;

}


